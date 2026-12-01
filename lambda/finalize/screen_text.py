from concurrent.futures import ThreadPoolExecutor

CHUNK = 4000


def file_flagged(client, guardrail_id, version, text):
    for start in range(0, len(text), CHUNK):
        r = client.apply_guardrail(
            guardrailIdentifier=guardrail_id, guardrailVersion=version,
            source="INPUT", content=[{"text": {"text": text[start:start + CHUNK]}}])
        if r["action"] == "GUARDRAIL_INTERVENED":
            return True
    return False


def screen_files(client, guardrail_id, version, files):
    paths = sorted(files)
    with ThreadPoolExecutor(max_workers=8) as pool:
        flags = list(pool.map(lambda p: file_flagged(client, guardrail_id, version, files[p]), paths))
    return [p for p, flagged in zip(paths, flags) if flagged]
