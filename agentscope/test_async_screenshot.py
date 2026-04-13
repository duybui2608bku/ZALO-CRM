import asyncio
from screenshot_tool import take_screenshot

async def async_main():
    res = take_screenshot('https://vnexpress.net')
    print(res)

asyncio.run(async_main())
