from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as handle:
    long_description = handle.read()

setup(
    name="lattice",
    version="0.1.0",
    description="Record and replay tool for AI agents. Wraps the Anthropic and OpenAI SDKs.",
    long_description=long_description,
    long_description_content_type="text/markdown",
    author="Alex",
    url="https://github.com/your-org/lattice",
    license="MIT",
    packages=find_packages(exclude=("tests", "examples")),
    python_requires=">=3.9",
    # Core Lattice has no runtime dependencies beyond the standard library.
    # The provider SDKs are only needed by your own code, so they are optional.
    install_requires=[],
    extras_require={
        "anthropic": ["anthropic>=0.30"],
        "openai": ["openai>=1.0"],
        "all": ["anthropic>=0.30", "openai>=1.0"],
        "dev": ["pytest>=7.0"],
    },
    classifiers=[
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ],
)
