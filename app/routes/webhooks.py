import hashlib
import hmac
import os
import logging
import json
from datetime import datetime

from fastapi import APIRouter, HTTPException, Request

from app.database import get_connection,update_task_status

from urllib.request import Request as URLRequest,urlopen

from app.services.reviewer import (
    review_code_quality_diff,
    review_dependency_diff,
    review_workflow_diff,
)

import time
from urllib.error import HTTPError,URLError

router = APIRouter()
WEBHOOK_SECRET = os.environ["GITHUB_WEBHOOK_SECRET"]
GITHUB_TOKEN = os.environ["GITHUB_TOKEN"]
review_tasks = []


@router.post("/webhook")
async def github_webhook(request: Request):
    body = await request.body()
    signature = request.headers.get("X-Hub-Signature-256", "")

    expected_signature = "sha256=" + hmac.new(
        WEBHOOK_SECRET.encode(),
        body,
        hashlib.sha256,
    ).hexdigest()

    if not hmac.compare_digest(signature, expected_signature):
        raise HTTPException(status_code=401, detail="Invalid signature")

    event_name = request.headers.get("X-GitHub-Event")
    delivery_id=request.headers.get("X-GitHub-Delivery")
    payload = await request.json()

    # GitHub sends a ping event when a webhook is first created. It is not a PR task.
    if event_name != "pull_request":
        return {"status": "ignored", "event": event_name}

    created_at=datetime.now().isoformat()
    action=payload.get("action")
    repository=payload.get("repository",{}).get("full_name")
    pull_request_number=payload.get("number")

    if not delivery_id:
        raise HTTPException(status_code=400,detail="Missing GitHub delivery ID")

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO review_tasks(
                event,repository,action,pull_request_number,
                status,created_at,delivery_id
            )
            VALUES(?,?,?,?,?,?,?)
            ON CONFLICT(delivery_id) DO NOTHING
            """,
            (
                event_name,
                repository,
                action,
                pull_request_number,
                "pending",
                created_at,
                delivery_id,
            ),
        )

        row=connection.execute(
            "SELECT * FROM review_tasks WHERE delivery_id=?",
            (delivery_id,),
        ).fetchone()

    return dict(row)

    
@router.get("/tasks/{task_id}")
def get_task(task_id:int):
    with get_connection() as connection:
        row=connection.execute(
            "SELECT * FROM review_tasks WHERE id=?",
            (task_id,),
        ).fetchone()

    if row is None:
        raise HTTPException(status_code=404,detail="Task not found")

    return dict(row)

def review_workflow_files(changed_files):
    notes=[]

    for file_path in changed_files:
        if file_path.startswith(".github/workflows/"):
            notes.append(
                f"{file_path}是工作流文件，请人工检查权限和密钥使用。"
            )
    return notes

def review_dependency_files(changed_files):
    notes=[]

    for file_path in changed_files:
        if file_path.endswith(("requirements.txt", "pyproject.toml")):
            notes.append(
                f"{file_path}有依赖更变，请检查新增或升级的包。"
            ) 

    return notes

def review_general_files(changed_files):
    return [f"检测到{len(changed_files)}个改动文件，请进行常规代码检查。"]

@router.get("/tasks/{task_id}/diff")
def get_task_diff(task_id:int):
    with get_connection() as connection:
        task=connection.execute(
            "SELECT repository,pull_request_number FROM review_tasks WHERE id=?",
            (task_id,),
        ).fetchone()

    if task is None:
        raise HTTPException(status_code=404,detail="Task not found")

    if not task["repository"] or task["pull_request_number"] is None:
        raise HTTPException(
            status_code=400,
            detail="This task is not a pull request task and cannot be reviewed.",
        )

    url=(
        f"https://api.github.com/repos/{task['repository']}"
        f"/pulls/{task['pull_request_number']}"
    )

    github_request=URLRequest(
        url,
        headers={
            "Accept":"application/vnd.github.diff",
            "User-Agent":"PR-Review-Assistant",
            "Authorization":f"Bearer {GITHUB_TOKEN}",
        },
    )

    for attempt in range(3):
        try:
            with urlopen(github_request,timeout=10) as response:
                diff=response.read().decode("utf-8")
            break
        except HTTPError as error:
            if error.code<500 or attempt==2:
                raise
        except URLError:
            if attempt==2:
                raise
        time.sleep(2**attempt)

    changed_files=[]
    added_lines=0
    removed_lines=0

    for line in diff.splitlines(): 
        if line.startswith("diff --git "):
            file_path=line.split(" b/",1)[1]
            changed_files.append(file_path)
        elif line.startswith("+") and not line.startswith("+++"):
            added_lines+=1
        elif line.startswith("-") and not line.startswith("---"):
            removed_lines+=1

    review_type="general"

    if any(path.startswith(".github/workflows/") for path in changed_files):
        review_type="workflow"
    elif any(path.endswith(("requirements.txt", "pyproject.toml")) for path in changed_files):
        review_type="dependencies"

    review_notes=[]
    checks_run=[]

    if any(path.startswith(".github/workflows/") for path in changed_files):
        checks_run.append("workflow")
        review_notes.extend(review_workflow_files(changed_files))

    if any(path.endswith(("requirements.txt", "pyproject.toml")) for path in changed_files):
        checks_run.append("dependencies")
        review_notes.extend(review_dependency_files(changed_files))

    if not review_notes:
        checks_run.append("general")
        review_notes.extend(review_general_files(changed_files))

    requires_human_review=len(review_notes)>0

    return {
        "task_id":task_id,
        "repository":task["repository"],
        "pull_request_number":task["pull_request_number"],
        "changed_files":changed_files,
        "added_lines":added_lines,
        "removed_lines":removed_lines,
        "diff":diff,
        "review_notes":review_notes,
        "requires_human_review":requires_human_review,
        "review_type":review_type,
        "checks_run":checks_run,
    }

@router.post("/tasks/{task_id}/review")
def review_task(task_id:int):
    try:
            update_task_status(task_id,"running")
            diff_result=get_task_diff(task_id)
            diff=diff_result["diff"]
            changed_files=diff_result["changed_files"]
        
            reviews=[]
        
            if any(path.startswith(".github/workflows/") for path in changed_files):
                reviews.append({
                    "agent":"workflow",
                    "result":review_workflow_diff(diff),
                })
        
            if any(path.endswith(("requirements.txt", "pyproject.toml")) for path in changed_files):
                reviews.append({
                    "agent":"dependencies",
                    "result":review_dependency_diff(diff),
                })
        
            if any(path.endswith(".py") for path in changed_files):
                reviews.append({
                    "agent":"code_quality",
                    "result":review_code_quality_diff(diff),
                })
        
            if not reviews:
                reviews.append({
                    "agent":"general",
                    "result":review_code_quality_diff(diff),
                })
        
            with get_connection() as connection:
                connection.execute(
                    "UPDATE review_tasks SET review_result=?,status=? WHERE id=?",
                    (json.dumps(reviews,ensure_ascii=False),"completed",task_id),
                )
            return {
                "task_id":task_id,
                "repository":diff_result["repository"],
                "pull_request_number":diff_result["pull_request_number"],
                "reviews":reviews,
            }
    except Exception:
        logging.exception("Review task %s failed",task_id)
        update_task_status(task_id,"failed")
        raise
