import { ReactNode } from "react";
import Header from "./Header";
import "./AppLayout.css";

interface Props {
  children: ReactNode;
}

export default function AppLayout({ children }: Props) {
  return (
    <div className="app-layout">
      <Header />
      <main className="app-layout__main">
        {children}
      </main>
    </div>
  );
}
