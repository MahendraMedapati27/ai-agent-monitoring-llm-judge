"""
Setup script for the LLM-as-Judge evaluation system.
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

with open("requirements.txt", "r", encoding="utf-8") as fh:
    requirements = [line.strip() for line in fh if line.strip() and not line.startswith("#")]

setup(
    name="llm-as-judge-evaluation",
    version="1.0.0",
    author="Your Name",
    author_email="your.email@example.com",
    description="LLM-as-Judge evaluation system for monitoring AI agents in production",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/ai-agent-monitoring-llm-judge",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
    python_requires=">=3.8",
    install_requires=requirements,
    extras_require={
        "dev": [
            "pytest>=7.4.0",
            "black>=23.0.0",
            "mypy>=1.5.0",
            "pylint>=2.17.0",
        ],
        "streamlit": [
            "streamlit>=1.28.0",
            "plotly>=5.17.0",
        ],
        "aws": [
            "boto3>=1.28.0",
        ],
        "snowflake": [
            "snowflake-connector-python>=3.0.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "llm-judge-eval=code.evaluation_engine:main",
            "llm-judge-continuous=code.continuous_evaluation:main",
        ],
    },
)
