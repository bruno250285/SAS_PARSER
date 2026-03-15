from parser.sas_splitter import split_sas_steps

with open("examples/test.sas") as f:
    code = f.read()

steps = split_sas_steps(code)

for step in steps:
    print("STEP TYPE:", step["type"])
    print(step["code"])
    print("-" * 40)
