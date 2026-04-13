"use client";

import { useState, useEffect, useRef, Suspense } from 'react';
import { useRouter } from 'next/navigation';
import { useSearchParams } from 'next/navigation';
import toast from 'react-hot-toast';

function LoginContent() {
  const router = useRouter();
  const [status, setStatus] = useState<"idle" | "loading" | "waiting_for_scan" | "success" | "error">("idle");
  const [qrTimestamp, setQrTimestamp] = useState<number>(() => Date.now());
  const [errorMsg, setErrorMsg] = useState('');
  const timeoutRef = useRef<NodeJS.Timeout | null>(null);
  const searchParams = useSearchParams();
  const autoTriggered = useRef(false);

  useEffect(() => {
    if (status === "success") {
      toast('Đăng nhập thành công', {
        icon: '🔔',
        style: {
          borderRadius: '10px',
          background: '#333',
          color: '#fff',
        },
      });
      // Redirect after a short delay so the user can see the success state briefly
      const timer = setTimeout(() => {
        router.push('/');
      }, 800);
      return () => clearTimeout(timer);
    }
  }, [status, router]);

  const handleLogin = async () => {
    setStatus("loading");
    
    // Changing state to "waiting_for_scan" will show the image from /qr.png
    timeoutRef.current = setTimeout(() => {
      setStatus(prev => {
        if (prev === "loading") {
          setQrTimestamp(Date.now());
          return "waiting_for_scan";
        }
        return prev;
      });
    }, 4000);

    try {
      const res = await fetch('/api/auth/start', { method: 'POST' });
      const data = await res.json();
      
      if (res.ok && data.success) {
        setStatus("success");
      } else {
        setStatus("error");
        setErrorMsg(data.error || 'Khởi tạo đăng nhập thất bại');
      }
    } catch (e: any) {
      setStatus("error");
      setErrorMsg(e.message || 'Lỗi kết nối máy chủ');
    }
  };

  useEffect(() => {
    return () => {
      if (timeoutRef.current) clearTimeout(timeoutRef.current);
    };
  }, []);

  useEffect(() => {
    if (searchParams.get('auto') === 'true' && !autoTriggered.current) {
      autoTriggered.current = true;
      handleLogin();
    }
  }, [searchParams]);

  return (
    <div className="flex flex-col items-center justify-center min-h-screen bg-[#f4f5f7] font-sans">
      <div className="w-full max-w-[380px] bg-white rounded-3xl shadow-[0_8px_30px_rgb(0,0,0,0.06)] overflow-hidden flex flex-col items-center pt-10 pb-12 px-8 box-border mx-4">
        {/* Header */}
        <div className="mb-8 flex flex-col items-center">
          <h1 className="text-[#0068ff] text-[40px] font-extrabold tracking-tight mb-2">Zalo</h1>
          <h2 className="text-gray-800 text-lg font-bold">Đăng nhập với máy tính</h2>
          <p className="text-gray-500 text-sm mt-1 text-center">Quét mã QR bằng ứng dụng Zalo để kết nối</p>
        </div>

        {/* Action/Display Area */}
        <div className="w-full flex-grow flex flex-col items-center justify-center min-h-[260px]">
          {status === "idle" && (
            <div className="flex flex-col w-full gap-4 w-full">
              <button
                onClick={handleLogin}
                className="w-full bg-[#0068ff] hover:bg-[#0055d4] transition-all duration-200 text-white font-medium py-[14px] px-4 rounded-full shadow-md active:scale-[0.98] text-base"
              >
                Lấy mã QR Đăng Nhập
              </button>
            </div>
          )}

          {status === "loading" && (
            <div className="flex flex-col items-center">
              <div className="w-48 h-48 bg-gray-50 rounded-2xl mb-4 flex flex-col items-center justify-center border border-gray-100 shadow-inner">
                <svg className="animate-spin h-8 w-8 text-[#0068ff] mb-3" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                </svg>
                <span className="text-gray-500 font-medium text-sm">Đang tạo mã...</span>
              </div>
            </div>
          )}

          {status === "waiting_for_scan" && (
            <div className="flex flex-col items-center w-full transition-opacity duration-300 opacity-100">
              <div className="p-3 border-[2px] border-[#0068ff] border-opacity-30 rounded-2xl bg-white mb-5 shadow-sm">
                <img 
                  src={`/qr.png?t=${qrTimestamp}`} 
                  alt="Zalo QR Code" 
                  className="w-48 h-48 object-contain rounded-xl"
                  onError={(e) => {
                    // Retry loading image if it failed (maybe still generating on disk)
                    setTimeout(() => setQrTimestamp(Date.now()), 1500);
                  }}
                />
              </div>
              <p className="text-[#0068ff] font-semibold text-center text-[15px] mb-1">
                Quét mã QR để kết nối
              </p>
            </div>
          )}

          {status === "success" && (
            <div className="flex flex-col items-center text-center transition-opacity duration-300 opacity-100">
              <div className="w-16 h-16 bg-green-50 text-green-500 rounded-full flex items-center justify-center mb-5 text-3xl shadow-sm border border-green-100">
                ✓
              </div>
              <h2 className="text-xl font-bold text-gray-800 mb-2">Đăng nhập thành công</h2>
              <p className="text-gray-500 text-sm">Khởi tạo kết nối hoàn tất.</p>
            </div>
          )}

          {status === "error" && (
            <div className="flex flex-col items-center text-center w-full transition-opacity duration-300 opacity-100">
              <div className="w-16 h-16 bg-red-50 text-red-500 rounded-full flex items-center justify-center mb-4 text-3xl shadow-sm border border-red-100">
                !
              </div>
              <h2 className="text-lg font-bold text-gray-800 mb-2">Lỗi Đăng Nhập</h2>
              <p className="text-red-500 text-sm mb-6 max-w-xs">{errorMsg}</p>
              <button
                onClick={() => setStatus("idle")}
                className="w-full bg-gray-100 hover:bg-gray-200 text-gray-700 font-medium py-[14px] px-4 rounded-full transition-colors text-base"
              >
                Thử lại
              </button>
            </div>
          )}
        </div>
      </div>
      
      {/* Footer */}
      <div className="mt-8 flex items-center text-[11px] text-gray-400 font-medium tracking-wider uppercase">
        <span className="opacity-70">Bảo mật bởi ZCA-JS</span>
      </div>
    </div>
  );
}

export default function LoginPage() {
  return (
    <Suspense fallback={
      <div className="flex min-h-screen items-center justify-center bg-[#f4f5f7]">
        <div className="w-8 h-8 rounded-full border-4 border-gray-200 border-t-blue-500 animate-spin"></div>
      </div>
    }>
      <LoginContent />
    </Suspense>
  );
}
