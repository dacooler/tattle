import frontend
import backend 
import asyncio
from frontend import dialog

async def main():
    await backend.start()
    try:
        await frontend.start(backend.send_message)
    finally:
        await backend.shutdown()


asyncio.run(main())
