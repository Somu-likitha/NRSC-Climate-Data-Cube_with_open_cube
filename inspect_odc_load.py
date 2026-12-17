
import inspect
from datacube import Datacube

print("DATACUBE LOAD SIGNATURE")
print(inspect.signature(Datacube.load))

print("\nOUTPUT GEOBOX SIGNATURE")
from datacube.api.core import output_geobox
print(inspect.signature(output_geobox))

print("\nLOAD DOCUMENTATION")
print(inspect.getdoc(Datacube.load))
