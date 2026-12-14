import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from mcp.server import MCPServer
from app.database import get_connection

mcp=MCPServer("PR Review Assistant")

@mcp.tool()
def get_review_task(task_id:int)->dict[str,object]:
    """按任务编号查询PR审查任务。"""
    with get_connection() as connection:
        row=connection.execute(
            "SELECT * FROM review_tasks WHERE id=?",
            (task_id,),
        ).fetchone()

    if row is None:
        return {"error":"Task not found"}

    return dict(row)

if __name__=="__main__":
    mcp.run()