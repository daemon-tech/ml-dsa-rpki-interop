import pathlib, runpy
tools = pathlib.Path("/work/tools/validate")
compare = runpy.run_path(str(tools/"compare-payloads.py"))
adapt = runpy.run_path(str(tools/"adapt_routinator.py"))
assert compare["vrp"]({"prefix":"192.0.2.0/24","max_length":24,"asn":0})[2] == 0
assert compare["aspa"]({"customer_asn":64496,"providers":[0]}) == (64496,(0,))
assert adapt["asn"]("AS0",allow_zero=True) == 0
assert adapt["providers"]({"providers":["AS0"]}) == [0]
for func, arg in ((adapt["asn"],"AS0"),(adapt["providers"],{"providers":["AS0","AS1"]}),
                  (compare["aspa"],{"customer_asn":0,"providers":[64500]}),
                  (compare["aspa"],{"customer_asn":64496,"providers":[0,64500]})):
    try: func(arg)
    except ValueError: pass
    else: raise AssertionError(arg)
print("8 AS0 semantic checks passed")
