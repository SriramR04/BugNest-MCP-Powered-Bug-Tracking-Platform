import { useState } from "react";
import Login from "./Login";
import Dashboard from "./Dashboard";
import { getToken, clearToken } from "./api";

export default function App() {
  const [authed, setAuthed] = useState(!!getToken());

  if (!authed) return <Login onLogin={() => setAuthed(true)} />;
  return (
    <Dashboard
      onLogout={() => {
        clearToken();
        setAuthed(false);
      }}
    />
  );
} 