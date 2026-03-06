from setuptools import find_packages, setup

package_name = "behavior"

setup(
    name=package_name,
    version="0.1.0",
    packages=find_packages(exclude=["test"]),
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="astreo",
    maintainer_email="dev@astreo",
    description="Behavior/planning node(s) that publish movement intents.",
    license="Apache-2.0",
    tests_require=["pytest"],
    entry_points={
        "console_scripts": [
            "behavior_node = behavior.behavior_node:main",
            "astreo_cli = behavior.astreo_cli:main",
        ],
    },
)
