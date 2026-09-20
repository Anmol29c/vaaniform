import "./globals.css";
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "VaaniForm — Voice-Based Form Filling",
  description: "Speak in your language. The form fills itself.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
