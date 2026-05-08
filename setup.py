"""AgentForge 安装配置"""

from setuptools import setup, find_packages

setup(
    name="agentforge",
    version="0.1.0",
    description="多智能体协作框架 - 基于ReAct、ToT的多Agent协作系统",
    author="Wang Jinding",
    python_requires=">=3.10",
    packages=find_packages(),
    install_requires=[
        "pydantic>=2.0.0",
        "numpy>=1.24.0",
        "tiktoken>=0.5.0",
        "openai>=1.0.0",
        "httpx>=0.25.0",
        "rich>=13.0.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "pytest-asyncio>=0.21.0",
        ],
    },
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ],
)
