import ssl
import requests
from bs4 import BeautifulSoup
from urllib.parse import quote_plus
from agentscope.tool import ToolResponse
from agentscope.message import TextBlock

def search_internet(tu_khoa: str) -> ToolResponse:
    """
    CÔNG CỤ TÌM KIẾM WEB INTERNET (TRÌNH DUYỆT TÌM KIẾM CHỮ).
    Hãy gọi công cụ này BẮT BUỘC mỗi khi người dùng hỏi các thông tin thời sự mới nhất hiện nay (giá vàng, tin tức sự kiện, luật mới, thời tiết), hoặc khi bạn không có sẵn kiến thức nội bộ để trả lời.
    """
    try:
        html_url = f"https://html.duckduckgo.com/html/?q={quote_plus(tu_khoa)}"
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"}
        res = requests.get(html_url, headers=headers, timeout=10)
        
        soup = BeautifulSoup(res.text, "html.parser")
        results = soup.find_all("div", class_="result__body")
        
        if not results:
            return ToolResponse(content=[TextBlock(text=f"Hệ thống mạng không tìm thấy thông tin nào về: {tu_khoa}", type="text")])
            
        tong_hop_tin_tuc = ""
        for stt, r in enumerate(results[:3]): # Lấy top 3
            title = r.find("a", class_="result__title").text.strip() if r.find("a", class_="result__title") else ""
            snippet = r.find("a", class_="result__snippet").text.strip() if r.find("a", class_="result__snippet") else ""
            link = r.find("a", class_="result__url").get("href", "") if r.find("a", class_="result__url") else ""
            
            tong_hop_tin_tuc += f"BÀI SỐ {stt+1}: {title}\n- Nguồn: {link}\n- Tóm tắt: {snippet}\n\n"
            
        return ToolResponse(content=[TextBlock(text=f"====== KẾT QUẢ TỪ MẠNG INTERNET ======\n{tong_hop_tin_tuc}\n\n--> Hãy dựa vào các thông tin nóng hổi này, kết hợp với nhận thức của bạn để tổng hợp thành câu trả lời tự nhiên nhất cho Sếp và Nhân viên nhé.", type="text")])
        
    except Exception as e:
        return ToolResponse(content=[TextBlock(text=f"Hiện tại mất kết nối mạng lưới Internet toàn cầu, mã lỗi: {str(e)}. Hãy thông báo cho user biết.", type="text")])
