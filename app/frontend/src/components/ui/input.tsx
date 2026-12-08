import type * as React from "react"
import { cn } from "@/lib/utils"

function Input({ className, type, ...props }: React.ComponentProps<"input">) {
  return (
    <input
      type={type}
      data-slot="input"
      className={cn(
        "h-field w-full min-w-0 rounded-control border border-input bg-card px-3 py-1 text-body transition-[color,box-shadow] outline-none selection:bg-primary selection:text-primary-foreground file:inline-flex file:h-7 file:border-0 file:bg-transparent file:text-label file:font-medium file:text-foreground placeholder:text-muted-foreground disabled:cursor-not-allowed disabled:bg-muted disabled:text-foreground-secondary",
        "focus-visible:border-primary focus-visible:ring-3 focus-visible:ring-ring",
        "aria-invalid:border-danger-solid aria-invalid:ring-danger-light",
        className
      )}
      {...props}
    />
  )
}

export { Input }
