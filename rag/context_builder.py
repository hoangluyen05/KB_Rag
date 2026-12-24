def build_context(chunks):
    return "\n\n".join(f"[{c['title']}] {c['content']}\nNguồn: {c['source_name']} — {c['source_url']}" for c in chunks)
