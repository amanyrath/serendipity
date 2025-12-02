"""
Main entry point for running the Serendipity API server.
"""

import uvicorn


def main():
    """Run the Serendipity API server."""
    uvicorn.run(
        "src.api.app:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info",
    )


if __name__ == "__main__":
    main()
