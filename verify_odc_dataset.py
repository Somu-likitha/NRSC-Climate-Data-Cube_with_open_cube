
from datacube import Datacube
from uuid import UUID

dataset_id = UUID("6b3d6b31-6a5e-4c9d-8e01-202010010001")

dc = Datacube(
    app="scatsat_verification",
    config=r"C:\nrsc\datacube_wind.conf"
)

try:
    dataset = dc.index.datasets.get(dataset_id)

    if dataset is None:
        print("ERROR: Dataset not found in ODC")
    else:
        print("DATASET FOUND IN ODC")
        print("ID:", dataset.id)
        print("Product:", dataset.product.name)
        print("Status:", "ARCHIVED" if dataset.is_archived else "ACTIVE")
        print("\nREGISTERED MEASUREMENTS:")

        for name in dataset.measurements:
            print("-", name)

        print("\nNumber of measurements:", len(dataset.measurements))

finally:
    dc.close()
