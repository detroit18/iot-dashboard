#!/usr/bin/env python3
"""RAG-enabled Python Coding Agent for the IoT Monitoring Dashboard.

Commands
  python agent.py build                     rebuild the RAG knowledge base
  python agent.py search "query"            show retrieved documentation
  python agent.py ask "question"            answer a question using RAG
  python agent.py develop <prompt-name>     generate a file (sensors | app | tests)
  python agent.py develop --file X --task "..."   free-form development prompt
  python agent.py test                      run automated tests
  python agent.py publish                   commit + push (asks for approval)

Workflow of `develop`:
  retrieve docs -> build prompt -> LLM generates file -> run tests ->
  on failure send errors back to LLM (error correction, max N times) ->
  show diff -> ask human approval -> git publish.
Only the Python standard library is used.
"""
import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import urllib.request
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))


def load_config():
    with open(os.path.join(HERE, "config.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    cfg["project_dir"] = os.path.abspath(os.path.join(HERE, cfg["project_dir"]))
    return cfg


# ============================== Ollama ==============================
def ollama_post(cfg, path, body, timeout=600):
    req = urllib.request.Request(
        cfg["ollama_url"] + path,
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    return urllib.request.urlopen(req, timeout=timeout)


def ollama_embed(cfg, texts):
    with ollama_post(cfg, "/api/embed", {"model": cfg["embed_model"], "input": texts}, 300) as r:
        return json.load(r)["embeddings"]


def ollama_chat(cfg, messages):
    """Stream the answer so the user sees progress."""
    body = {"model": cfg["chat_model"], "messages": messages, "stream": True,
            "think": False, "options": {"temperature": 0.2, "num_ctx": 8192}}
    out = []
    try:
        resp = ollama_post(cfg, "/api/chat", body)
    except urllib.error.HTTPError:
        body.pop("think")  # older Ollama / models without thinking support
        resp = ollama_post(cfg, "/api/chat", body)
    with resp as r:
        for line in r:
            if not line.strip():
                continue
            chunk = json.loads(line)
            piece = chunk.get("message", {}).get("content", "")
            out.append(piece)
            print(piece, end="", flush=True)
            if chunk.get("done"):
                break
    print()
    return "".join(out)


# ============================== RAG ==============================
TOKEN = re.compile(r"[a-zA-Z_][a-zA-Z0-9_]+")


def tokenize(text):
    return [t.lower() for t in TOKEN.findall(text)]


def chunk_markdown(text, source, max_chars=900):
    """Split a markdown file on ## headings, then by size."""
    title = text.splitlines()[0].lstrip("# ").strip() if text else source
    sections = re.split(r"\n(?=## )", text)
    chunks = []
    for sec in sections:
        sec = sec.strip()
        while sec:
            part, sec = sec[:max_chars], sec[max_chars:]
            chunks.append({"source": source, "title": title, "text": part})
    return chunks


def build_index(cfg):
    kdir = os.path.join(HERE, cfg["knowledge_dir"])
    chunks = []
    for name in sorted(os.listdir(kdir)):
        if name.endswith((".md", ".txt")):
            with open(os.path.join(kdir, name), encoding="utf-8") as f:
                chunks += chunk_markdown(f.read(), name)

    mode = cfg["retriever"]
    if mode in ("auto", "ollama"):
        try:
            vectors = ollama_embed(cfg, [c["text"] for c in chunks])
            for c, v in zip(chunks, vectors):
                c["vector"] = v
            mode = "ollama"
        except Exception as exc:
            if cfg["retriever"] == "ollama":
                raise
            print(f"[rag] embeddings unavailable ({exc}); using TF-IDF")
            mode = "tfidf"

    df = Counter()
    for c in chunks:
        c["tokens"] = Counter(tokenize(c["title"] + " " + c["text"]))
        df.update(set(c["tokens"]))
    index = {"mode": mode, "n": len(chunks), "df": df, "chunks": chunks}
    with open(os.path.join(HERE, cfg["index_file"]), "w", encoding="utf-8") as f:
        json.dump(index, f)
    files = sorted({c["source"] for c in chunks})
    print(f"[rag] indexed {len(chunks)} chunks from {len(files)} documents (mode={mode})")
    for name in files:
        print("   -", name)


def load_index(cfg):
    path = os.path.join(HERE, cfg["index_file"])
    if not os.path.exists(path):
        build_index(cfg)
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1
    nb = math.sqrt(sum(y * y for y in b)) or 1
    return dot / (na * nb)


def tfidf_vec(tokens, df, n):
    return {t: (1 + math.log(c)) * math.log((n + 1) / (df.get(t, 0) + 1)) + 0.0
            for t, c in tokens.items()}


def sparse_cos(a, b):
    dot = sum(v * b.get(t, 0) for t, v in a.items())
    na = math.sqrt(sum(v * v for v in a.values())) or 1
    nb = math.sqrt(sum(v * v for v in b.values())) or 1
    return dot / (na * nb)


def retrieve(cfg, query, k=None):
    k = k or cfg["top_k"]
    idx = load_index(cfg)
    chunks = idx["chunks"]
    if idx["mode"] == "ollama":
        q = ollama_embed(cfg, [query])[0]
        scored = [(cosine(q, c["vector"]), c) for c in chunks]
    else:
        q = tfidf_vec(Counter(tokenize(query)), idx["df"], idx["n"])
        scored = [(sparse_cos(q, tfidf_vec(c["tokens"], idx["df"], idx["n"])), c) for c in chunks]
    scored.sort(key=lambda x: x[0], reverse=True)
    return scored[:k]


def format_context(results):
    return "\n\n".join(f"[{c['source']} — {c['title']}]\n{c['text']}" for _, c in results)


# ============================== Dev loop ==============================
def run_tests(cfg):
    """Run every configured test command. Returns (ok, combined_output)."""
    output = []
    for cmd in cfg["test_commands"]:
        print(f"$ {cmd}")
        p = subprocess.run(cmd, shell=True, cwd=cfg["project_dir"],
                           capture_output=True, text=True,
                           env={**os.environ, "PYTHONPYCACHEPREFIX": "/tmp/pycache"})
        text = (p.stdout + p.stderr).strip()
        print(text[-3000:])
        output.append(f"$ {cmd}\n{text}")
        if p.returncode != 0:
            return False, "\n".join(output)[-6000:]
    return True, "\n".join(output)


def extract_code(answer):
    blocks = re.findall(r"```(?:[a-zA-Z0-9_+-]*)\n(.*?)```", answer, re.S)
    if blocks:
        return max(blocks, key=len).rstrip() + "\n"
    return answer.strip() + "\n"


def insert_code(original, new_code):
    """Insert new code before the MQTT section / __main__ block, or at the end."""
    for marker in ("# ---------------- MQTT client", 'if __name__ == "__main__":'):
        pos = original.find(marker)
        if pos != -1:
            return original[:pos] + new_code.strip() + "\n\n\n" + original[pos:]
    return original.rstrip() + "\n\n\n" + new_code.strip() + "\n"


def read_project_files(cfg, exclude):
    parts = []
    for rel in cfg["source_files"]:
        path = os.path.join(cfg["project_dir"], rel)
        if rel != exclude and os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                parts.append(f"### {rel}\n```\n{f.read()}\n```")
    return "\n\n".join(parts)


def develop(cfg, target_file, task, query, mode="full"):
    m = cfg["mqtt"]
    for key, val in {"{broker}": m["broker"], "{port}": str(m["port"]), "{topics}": ", ".join(m["topics"])}.items():
        task = task.replace(key, val)
    results = retrieve(cfg, query or task)
    print("[rag] retrieved:", ", ".join(f"{c['source']}({s:.2f})" for s, c in results))

    path = os.path.join(cfg["project_dir"], target_file)
    backup = path + ".bak"
    if os.path.exists(path):
        shutil.copy2(path, backup)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    original = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
    if mode == "append":
        instruction = (f"Return ONLY the NEW code to add to `{target_file}` (new functions/routes), "
                       "in one ```python block. Do not repeat existing code. Use names that already exist in the file.")
    else:
        instruction = f"Return the complete file `{target_file}`, keeping every existing function and variable."

    messages = [
        {"role": "system", "content": cfg["system_prompt"]},
        {"role": "user", "content":
            f"Documentation:\n{format_context(results)}\n\n"
            f"MQTT broker: {m['broker']}:{m['port']}, topics: {', '.join(m['topics'])}\n"
            f"Dependencies: {', '.join(cfg['dependencies'])}\n\n"
            f"Other project files:\n{read_project_files(cfg, target_file)}\n\n"
            f"Current content of `{target_file}`:\n```\n{original}\n```\n\n"
            f"TASK: {task}\n\n{instruction}"},
    ]

    for attempt in range(1, cfg["max_fix_attempts"] + 1):
        print(f"\n===== attempt {attempt}: generating {target_file} with {cfg['chat_model']} =====")
        answer = ollama_chat(cfg, messages)
        code = extract_code(answer)
        if mode == "append":
            code = insert_code(original, code)
        with open(path, "w", encoding="utf-8") as f:
            f.write(code)
        ok, log = run_tests(cfg)
        if ok:
            print(f"\n[agent] tests passed on attempt {attempt}")
            if os.path.exists(backup):
                os.remove(backup)
            return True
        print(f"\n[agent] tests failed, asking the model to fix the errors")
        messages += [
            {"role": "assistant", "content": answer},
            {"role": "user", "content":
                f"The tests failed with this output:\n```\n{log}\n```\n"
                f"Fix it. {instruction}"},
        ]

    print("[agent] could not produce a passing version; restoring the previous file")
    if os.path.exists(backup):
        shutil.move(backup, path)
    return False


def git(cfg, *args):
    print("$ git", " ".join(args))
    return subprocess.run(["git", *args], cwd=cfg["project_dir"], text=True)


def publish(cfg, message=None):
    ok, _ = run_tests(cfg)
    if not ok:
        print("[agent] tests fail — publication refused")
        return False
    git(cfg, "status", "--short")
    git(cfg, "diff", "--stat")
    answer = input("\nPublish these changes to GitHub? [y/N] ").strip().lower()
    if answer != "y":
        print("[agent] publication cancelled by user")
        return False
    message = message or input("Commit message: ").strip() or "update dashboard"
    git(cfg, "add", "-A")
    git(cfg, "commit", "-m", f"{cfg['git']['commit_prefix']} {message}")
    return git(cfg, "push", cfg["git"]["remote"], cfg["git"]["branch"]).returncode == 0


# ============================== CLI ==============================
def main():
    cfg = load_config()
    p = argparse.ArgumentParser(description="RAG coding agent for the IoT dashboard")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build")
    s = sub.add_parser("search"); s.add_argument("query"); s.add_argument("-k", type=int)
    a = sub.add_parser("ask"); a.add_argument("question")
    d = sub.add_parser("develop")
    d.add_argument("prompt", nargs="?", help="name from config.json prompts")
    d.add_argument("--file"); d.add_argument("--task")
    d.add_argument("--append", action="store_true", help="model writes only new code")
    d.add_argument("--publish", action="store_true", help="ask to publish after success")
    sub.add_parser("test")
    pu = sub.add_parser("publish"); pu.add_argument("-m", "--message")
    args = p.parse_args()

    if args.cmd == "build":
        build_index(cfg)
    elif args.cmd == "search":
        for score, c in retrieve(cfg, args.query, args.k):
            print(f"\n--- {score:.3f}  {c['source']} | {c['title']}\n{c['text'][:500]}")
    elif args.cmd == "ask":
        ctx = format_context(retrieve(cfg, args.question))
        ollama_chat(cfg, [
            {"role": "system", "content": "Answer using only the documentation provided."},
            {"role": "user", "content": f"Documentation:\n{ctx}\n\nQuestion: {args.question}"}])
    elif args.cmd == "develop":
        if args.prompt:
            pr = cfg["prompts"][args.prompt]
            ok = develop(cfg, pr["file"], pr["task"], pr.get("query"), pr.get("mode", "full"))
        elif args.file and args.task:
            ok = develop(cfg, args.file, args.task, None, "append" if args.append else "full")
        else:
            p.error("give a prompt name or --file and --task")
        if ok and args.publish:
            publish(cfg)
        sys.exit(0 if ok else 1)
    elif args.cmd == "test":
        sys.exit(0 if run_tests(cfg)[0] else 1)
    elif args.cmd == "publish":
        sys.exit(0 if publish(cfg, args.message) else 1)


if __name__ == "__main__":
    main()
