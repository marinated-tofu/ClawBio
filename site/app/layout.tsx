import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "ClawBio docs",
  description:
    "How ClawBio skills are built and maintained, for contributors, researchers, clinicians and agents.",
};

// Picks the saved theme, or the system one, before first paint.
const themeScript = `try{var t=localStorage.getItem("theme");if(t==="dark"||(!t&&matchMedia("(prefers-color-scheme: dark)").matches))document.documentElement.classList.add("dark")}catch(e){}`;

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" suppressHydrationWarning className="h-full antialiased">
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeScript }} />
      </head>
      <body className="flex min-h-full flex-col">{children}</body>
    </html>
  );
}
