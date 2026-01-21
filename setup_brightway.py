from bw2data import projects, databases, Method, get_node, methods
from bw2data.ia_data_store import ImpactAssessmentDataStore
from bw2data.backends.proxies import Activity
from bw2data.utils import get_geocollection
from bw2io import bw2setup


# Monkeypatch to fix bw2io list/tuple issue by overriding Method.write
def patched_write(self, data, process=True):
    if self.name not in self._metadata:
        self.register()
    self.metadata["num_cfs"] = len(data)

    def normalize_ids(line):
        # PATCH: Fix list vs tuple issue
        if isinstance(line[0], list):
            # Ensure we convert the list key to tuple, but keep the rest of the line
            if len(line) > 1:
                line = (tuple(line[0]), *line[1:])
            else:
                line = (tuple(line[0]),)

        if isinstance(line[0], Activity):
            return (line[0].id, *line[1:])
        elif isinstance(line[0], tuple):
            return (get_node(key=line[0]).id, *line[1:])
        elif not isinstance(line[0], int):
            raise ValueError(
                f"Can't understand elementary flow identifier {line[0]} in data line {line}"
            )
        else:
            return tuple(line)

    data = [normalize_ids(line) for line in data]
    third = lambda x: x[2] if len(x) == 3 else None

    geocollections = {
        get_geocollection(third(elem), default_global_location=True) for elem in data
    }
    if None in geocollections:
        geocollections.discard(None)

    self.metadata["geocollections"] = sorted(geocollections)
    # Call parent class write method
    ImpactAssessmentDataStore.write(self, data, process=process)
    methods.flush()


Method.write = patched_write

# Set the project name
project_name = "Antigravity_SOCA"
projects.set_current(project_name)

print(f"Current project set to: {projects.current}")

from bw2io import create_default_lcia_methods

# Setup biosphere3 if not already present
if "biosphere3" not in databases:
    print("Setting up biosphere3 database...")
    bw2setup()
    print("Biosphere3 setup complete.")
else:
    print("Biosphere3 database already exists. Checking methods...")
    if len(methods) < 10:
        print("LCIA methods missing. Installing...")
        create_default_lcia_methods(overwrite=True)
        print("LCIA methods setup complete.")
    else:
        print("LCIA methods already exist.")

print("Brightway2 environment setup complete.")
