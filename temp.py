import frontend
import backend 
import asyncio
from frontend import dialog

async def main():
    shutdown = await backend.start()
    try:
        await frontend.start(backend.send_message)
    finally:
        await shutdown()
        print("Thank you for using \x1B[3mTattle!")


asyncio.run(main())
