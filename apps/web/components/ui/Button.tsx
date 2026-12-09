import React from "react";

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "secondary" | "danger";
}

export function Button({ variant = "primary", className = "", children, ...props }: ButtonProps) {
  const styles: Record<string, React.CSSProperties> = {
    primary: {
      backgroundColor: "var(--brand)",
      color: "var(--brand-ink)",
      borderColor: "var(--brand)",
    },
    secondary: {
      backgroundColor: "var(--surface)",
      color: "var(--ink)",
      borderColor: "var(--border)",
    },
    danger: {
      backgroundColor: "var(--verdict-stop)",
      color: "var(--verdict-stop-ink)",
      borderColor: "var(--verdict-stop)",
    },
  };

  return (
    <button
      type="button"
      className={`min-h-[48px] min-w-[48px] inline-flex items-center justify-center gap-2 px-5 py-3 rounded-2xl border font-semibold whitespace-normal text-center leading-snug ${className}`}
      style={styles[variant]}
      {...props}
    >
      {children}
    </button>
  );
}
