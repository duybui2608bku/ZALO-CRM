import asyncio
from screenshot_tool import take_screenshot

async def async_main():
    res = take_screenshot('https://vnexpress.net')
    print("RESULT:", res)

if __name__ == "__main__":
    asyncio.run(async_main())
