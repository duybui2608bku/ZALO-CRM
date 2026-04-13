import os
import time
from playwright.sync_api import sync_playwright

from agentscope.tool import ToolResponse
from agentscope.message import TextBlock

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # agentscope/ root
SCREENSHOTS_DIR = os.path.join(BASE_DIR, "screenshots")
os.makedirs(SCREENSHOTS_DIR, exist_ok=True)

from concurrent.futures import ThreadPoolExecutor


def _run_playwright_sync(url: str, file_path: str) -> None:
    """Chụp nhanh 1 URL duy nhất."""
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 720})
        page.goto(url, timeout=30000)
        page.wait_for_timeout(3000)
        page.screenshot(path=file_path, full_page=True)
        browser.close()


def _run_playwright_navigate(url: str, click_texts: list, file_path: str, full_page: bool) -> str:
    """Mở URL, click qua nhiều trang theo danh sách link, rồi chụp ảnh."""
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 720})
        page.goto(url, timeout=30000)
        page.wait_for_timeout(3000)

        log = f"Đã mở trang: {url}\n"

        for link_text in click_texts:
            link_text = link_text.strip()
            if not link_text:
                continue
            try:
                # Tìm link/button chứa text (flexible matching)
                locator = page.get_by_role("link", name=link_text)
                if locator.count() == 0:
                    # Thử tìm theo text bình thường
                    locator = page.locator(f"a:has-text('{link_text}'), button:has-text('{link_text}')")
                
                if locator.count() > 0:
                    locator.first.click()
                    page.wait_for_timeout(3000)
                    log += f"✅ Đã click vào: \"{link_text}\" → {page.url}\n"
                else:
                    log += f"⚠️ Không tìm thấy link/nút: \"{link_text}\"\n"
            except Exception as e:
                log += f"❌ Lỗi khi click \"{link_text}\": {str(e)}\n"

        page.screenshot(path=file_path, full_page=full_page)
        browser.close()
        return log


def take_screenshot(url: str) -> ToolResponse:
    """
    CÔNG CỤ CHỤP ẢNH MÀN HÌNH MỘT TRANG WEB. Chỉ chụp 1 URL duy nhất, không điều hướng.
    Dùng khi user muốn chụp nhanh 1 trang web cụ thể.
    Tham số url phải là URL đầy đủ (ví dụ: https://vnexpress.net).
    """
    if not url.startswith("http"):
        url = "https://" + url

    file_name = f"screenshot_{int(time.time())}.png"
    file_path = os.path.join(SCREENSHOTS_DIR, file_name)

    try:
        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(_run_playwright_sync, url, file_path)
            future.result(timeout=40)

        return ToolResponse(content=[TextBlock(text=f"THÀNH CÔNG: Ảnh chụp tại {file_path}.\n\nLỆNH BẮT BUỘC: Bạn PHẢI in nguyên văn đường dẫn file sau vào cuối câu trả lời: {file_path}", type="text")])
    except Exception as e:
        return ToolResponse(content=[TextBlock(text=f"Gặp lỗi khi chụp ảnh trang {url}: {str(e)}", type="text")])


def browse_and_screenshot(url: str, click_sequence: str, full_page: str = "no") -> ToolResponse:
    """
    CÔNG CỤ DUYỆT WEB THÔNG MINH: Mở trang web, tự động click qua nhiều link/menu/nút, rồi chụp màn hình.
    Dùng khi user yêu cầu VÀO TRANG WEB → TÌM DANH MỤC → VÀO SẢN PHẨM → CHỤP ẢNH.

    Tham số:
    - url: URL trang web bắt đầu (ví dụ: https://viettienplastic.vn)
    - click_sequence: Danh sách tên link/nút cần click, PHÂN CÁCH BỞI DẤU ||
      Ví dụ: "Thùng nhựa || Hộp Nhựa Đựng Linh Kiện DT3"
      Bot sẽ click lần lượt từng link theo thứ tự.
    - full_page: "yes" nếu muốn chụp toàn bộ trang (cuộn hết), "no" nếu chỉ chụp phần hiện tại trên màn hình.
    """
    if not url.startswith("http"):
        url = "https://" + url

    click_texts = [t.strip() for t in click_sequence.split("||") if t.strip()]

    file_name = f"screenshot_{int(time.time())}.png"
    file_path = os.path.join(SCREENSHOTS_DIR, file_name)
    should_full_page = full_page.lower() in ("yes", "true", "1")

    try:
        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(_run_playwright_navigate, url, click_texts, file_path, should_full_page)
            nav_log = future.result(timeout=60)

        return ToolResponse(content=[TextBlock(
            text=f"THÀNH CÔNG: Đã duyệt web và chụp ảnh!\n\nNhật ký điều hướng:\n{nav_log}\nẢnh chụp tại: {file_path}\n\nLỆNH BẮT BUỘC: Bạn PHẢI in nguyên văn đường dẫn file sau vào cuối câu trả lời: {file_path}",
            type="text"
        )])
    except Exception as e:
        return ToolResponse(content=[TextBlock(text=f"Gặp lỗi khi duyệt web {url}: {str(e)}", type="text")])
