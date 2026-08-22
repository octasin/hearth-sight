"""Entry point for manual card image regeneration via regeneration_queue.toml."""
import sys

from src.infra.pg import connect
from src.card_image.regen import read_queue, regenerate, clear_queue, delete_queue


def _show_queue(ids):
    """Display queue contents with card names from PG."""
    if not ids:
        print("再生队列为空。")
        return

    # Look up names from PG
    names = {}
    try:
        conn = connect()
        cur = conn.cursor()
        cur.execute(
            "SELECT m_id, (m_name ->> 'zhCN') FROM card_asset_data WHERE version_id = (SELECT max(id) FROM version) AND m_id = ANY(%s)",
            (sorted(ids),),
        )
        names = {row[0]: row[1] or "(无中文名)" for row in cur.fetchall()}
        conn.close()
    except Exception as e:
        print(f"(无法连接 PG 获取卡名: {e})")

    print(f"队列中有 {len(ids)} 张卡:\n")
    for dbf_id in sorted(ids):
        name = names.get(dbf_id, "?")
        print(f"  {dbf_id} · {name}")
    print()


def run():
    ids = read_queue()
    _show_queue(ids)

    if not ids:
        return

    print("操作:")
    print("  [1] 立即重新生成")
    print("  [2] 清空队列（不生成）")
    print("  [其他] 退出")

    try:
        choice = input("\n> ").strip()
    except (EOFError, KeyboardInterrupt):
        print()
        return

    if choice == "1":
        print(f"\n开始重新生成 {len(ids)} 张卡...")
        collected = regenerate(list(ids))
        clear_queue()
        print(f"完成，共收集 {collected} 张图。")
    elif choice == "2":
        clear_queue()
        print("队列已清空。")
    else:
        print("已取消。")


if __name__ == "__main__":
    run()
