import sqlite3
from typing import Dict, Optional, Tuple, List

def insert_message(conn: sqlite3.Connection, msg: Dict) -> str:
    try:
        conn.execute("""
            INSERT INTO messages
            (message_id, from_msisdn, to_msisdn, ts, text, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            msg["message_id"],
            msg["from"],
            msg["to"],
            msg["ts"],
            msg.get("text"),
            msg["created_at"],
        ))
        conn.commit()
        return "created"
    except sqlite3.IntegrityError:
        return "duplicate"


def fetch_messages(
    conn,
    limit: int,
    offset: int,
    from_msisdn: Optional[str],
    since: Optional[str],
    q: Optional[str],
):
    where = "WHERE 1=1"
    params = []

    if from_msisdn:
        where += " AND from_msisdn=?"
        params.append(from_msisdn)

    if since:
        where += " AND ts>=?"
        params.append(since)

    if q:
        where += " AND LOWER(text) LIKE ?"
        params.append(f"%{q.lower()}%")

    total = conn.execute(
        f"SELECT COUNT(*) FROM messages {where}",
        params
    ).fetchone()[0]

    rows = conn.execute(f"""
        SELECT message_id, from_msisdn, to_msisdn, ts, text
        FROM messages
        {where}
        ORDER BY ts ASC, message_id ASC
        LIMIT ? OFFSET ?
    """, params + [limit, offset]).fetchall()

    data = [{
        "message_id": r[0],
        "from": r[1],
        "to": r[2],
        "ts": r[3],
        "text": r[4],
    } for r in rows]

    return data, total


def fetch_stats(conn):
    total = conn.execute("SELECT COUNT(*) FROM messages").fetchone()[0]

    senders = conn.execute("""
        SELECT from_msisdn, COUNT(*) AS c
        FROM messages
        GROUP BY from_msisdn
        ORDER BY c DESC
        LIMIT 10
    """).fetchall()

    first_last = conn.execute(
        "SELECT MIN(ts), MAX(ts) FROM messages"
    ).fetchone()

    return {
        "total_messages": total,
        "senders_count": len(senders),
        "messages_per_sender": [
            {"from": s[0], "count": s[1]} for s in senders
        ],
        "first_message_ts": first_last[0],
        "last_message_ts": first_last[1],
    }
