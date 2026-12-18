import type { Metadata } from "next";
import { ThemeProvider } from "@/components/ThemeProvider";
import "./globals.css";

export const metadata: Metadata = {
  title: "LostRevenue — Website Conversion Intelligence & Revenue Optimization",
  description:
    "Stop losing customers. Find the leaks. Fix the experience. Discover conversion barriers, understand website friction, and receive evidence-backed recommendations.",
  openGraph: {
    title: "LostRevenue — Website Conversion Intelligence",
    description: "Discover why visitors leave without converting and get evidence-backed fixes.",
    type: "website",
  },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className="min-h-screen font-sans">
        <ThemeProvider>{children}</ThemeProvider>
      </body>
    </html>
  );
}
