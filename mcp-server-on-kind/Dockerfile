# The MCP server as an image, to run it in the cluster (step 10)
FROM ghcr.io/astral-sh/uv:0.12.3-python3.14-trixie-slim
RUN useradd --create-home --uid 1000 app
USER 1000
WORKDIR /home/app
COPY server.py .
# Install the packages now, so the pod starts fast
RUN uv sync --script server.py
CMD ["uv", "run", "--offline", "--script", "server.py"]
