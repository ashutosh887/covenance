def chains_to(edges, denied):
    by_package = {}
    for e in edges:
        by_package.setdefault(e["dependency"], []).append(e)
    owner_of = lambda f: f.split("/")[1] if f.startswith("vendor/") else None
    chains = []
    stack = [([denied["file"], denied["dependency"]], denied["file"])]
    while stack:
        path, file = stack.pop()
        owner = owner_of(file)
        if owner is None:
            chains.append(path)
            continue
        parents = by_package.get(owner, [])
        if not parents:
            chains.append(path)
        for p in parents:
            if p["file"] in path:
                continue
            stack.append(([p["file"]] + path, p["file"]))
    return chains
