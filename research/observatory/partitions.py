"""Translate the optional initial recurrent layout without changing the spatial reference."""


def add_arguments(parser):
    division = parser.add_mutually_exclusive_group()
    division.add_argument("--hemispheres", type=int, help="balanced initial partition")
    division.add_argument(
        "--hemisphere-sizes",
        type=lambda s: [int(v) for v in s.split(",")],
        help="positive sizes adding up to --cells",
    )
    parser.add_argument(
        "--bridges", type=int, help="initial outgoing contacts to the next part per cell"
    )
    tissue = parser.add_mutually_exclusive_group()
    tissue.add_argument("--layers", type=int, help="equal layers within each part")
    tissue.add_argument("--clusters", type=int, help="equal clusters within each part")
    parser.add_argument(
        "--fixed-topology",
        action="store_true",
        help="disable formation and pruning while retaining weight learning and homeostasis",
    )


def construction(args, cells, fanout):
    result = {"fixed_topology": True} if args.fixed_topology else {}
    sizes = args.hemisphere_sizes
    n = args.hemispheres if sizes is None else len(sizes)
    if n is None:
        if any(v is not None for v in (args.bridges, args.layers, args.clusters)):
            raise ValueError("select --hemispheres or --hemisphere-sizes")
        return result
    if not 1 <= n <= cells:
        raise ValueError("select between one and --cells hemispheres")
    if sizes is None:
        sizes = [cells // n + int(i < cells % n) for i in range(n)]
    if min(sizes) < 1 or sum(sizes) != cells:
        raise ValueError("positive hemisphere sizes must add up to --cells")
    bridges = int(n > 1) if args.bridges is None else args.bridges
    if not 0 <= bridges <= min(fanout, min(sizes)) or (n == 1 and bridges):
        raise ValueError("invalid number of bridges for the selected parts")
    tissue = "Mixed"
    for name, value in (("Layers", args.layers), ("Clusters", args.clusters)):
        if value is not None:
            if value < 2 or any(width % value for width in sizes):
                raise ValueError("each part needs evenly sized layers or clusters")
            tissue = {name: value}
    # The native constructor checks actual slot counts. Spatially sparse
    # graphs can have fewer outgoing contacts than the requested fanout.
    result["hemispheres"] = {"sizes": sizes, "bridges": bridges, "tissue": tissue}
    return result


def check_continuation(args, config):
    overrides = construction(args, config["cells"], config["fanout"])
    if any(config.get(k) != v for k, v in overrides.items()):
        raise ValueError(
            "cannot change initial hemisphere layout or structural development on resume"
        )


def check_header(config, header):
    layout = config.get("hemispheres")
    recorded = header.get("hemispheres")
    if layout is None:
        if recorded is not None:
            raise ValueError("unexpected hemisphere layout")
        return
    from sensory_model.audit_visual_graph import members

    first = (
        config["resolution"] ** 2
        * (3 if config["rgb"] else 1)
        * (2 if config["coding"] == "on_off" else 1)
    )
    if sum(layout["sizes"]) != config["cells"] or recorded != {
        "recipe": layout,
        "parts": members(config["seed"], layout["sizes"], first),
    }:
        raise ValueError("incorrect hemisphere assignment in observer header")
