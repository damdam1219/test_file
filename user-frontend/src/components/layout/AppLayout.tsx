import { type ReactNode } from "react";
import Header from "./Header";
import "./AppLayout.css";

interface Props {
  children:    ReactNode;
  onLogout:    () => void;
  displayName?: string;
}

export default function AppLayout({ children, onLogout, displayName = "사용자" }: Props) {

  return (
    <div className="app-layout">
      <Header onLogout={onLogout} displayName={displayName} />
      <main className="app-layout__main">
        {children}
      </main>
    </div>
  );
}
