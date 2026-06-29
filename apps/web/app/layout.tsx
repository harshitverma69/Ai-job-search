import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "AI Career OS",
  description: "Autonomous AI Career Operating System",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
