import json


def persist(c, chat, result):
    message = c.execute(
        "insert into messages(chat,question,answer) values(?,?,?)",
        (chat, result["question"], json.dumps(result)),
    ).lastrowid
    c.executemany(
        "insert into citations values(?,?)",
        [(message, json.dumps(h)) for h in result["hits"]],
    )
