import { type ReactNode } from "react";
import Header from "./Header";
import "./AppLayout.css";

interface Props {
  children: ReactNode;
  onLogout: () => void;
}

export default function AppLayout({ children, onLogout }: Props) {
  return (
    <div className="app-layout">
      <Header onLogout={onLogout} />
      <main className="app-layout__main">
        {children}
      </main>
    </div>
  );
}
