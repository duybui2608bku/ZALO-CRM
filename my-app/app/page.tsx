import { redirect } from "next/navigation";
import { isUserAuthenticated } from "@/app/lib/zalo";
import ChatUI from "./components/ChatUI";

export default function Home() {
  if (!isUserAuthenticated()) {
    redirect("/login");
  }

  return (
    <main className="w-full h-screen overflow-hidden bg-white">
      <ChatUI />
    </main>
  );
}
