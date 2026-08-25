import type { Metadata } from "next";
import "./globals.css";
import { AppFrame } from "@/components/AppFrame";

export const metadata: Metadata = {
  title: "Anomaly Twin Academy",
  description: "NVIDIA DLI Applications of AI for Anomaly Detection — digital-twin learning platform",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="dark">
      <body>
        <AppFrame>{children}</AppFrame>
      </body>
    </html>
  );
}
