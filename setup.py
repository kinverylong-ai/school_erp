from setuptools import find_packages, setup

with open("requirements.txt") as f:
	install_requires = f.read().strip().split("\n")
install_requires = [r for r in install_requires if r and not r.startswith("#")]

version = "0.0.1"

setup(
	name="school_erp",
	version=version,
	description="School ERP Custom App for CBSE and PSEB Indian Schools",
	author="Delhi Public Academy",
	author_email="admin@delhipublicacademy.edu.in",
	packages=find_packages(),
	zip_safe=False,
	include_package_data=True,
	install_requires=install_requires
)
