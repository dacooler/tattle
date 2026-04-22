import frontend
import backend 
import asyncio

async def main():
    back = backend.Backend(5555)
    front = frontend.Frontend(back)
    back.set_update_msg(front.updateMsgs)
    back.set_username(front.getUsername())
    back.set_dialog(front.dialog)
    await back.start()
    try:
        await front.start()
    finally:
        await back.shutdown()
        print("Thank you for using Tattle!")


asyncio.run(main())
