from bw2data import projects, databases, methods

projects.set_current("Antigravity_SOCA")

print(f"Current project: {projects.current}")
print(f"Databases setup: {list(databases)}")
print(f"Number of methods: {len(methods)}")

if "biosphere3" in databases:
    print("SUCCESS: Brightway2 environment appears to be working correctly.")
else:
    print("WARNING: biosphere3 missing. Setup might have failed.")
