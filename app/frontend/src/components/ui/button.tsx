import type * as React from "react"
import { Slot } from "radix-ui"
import { cn } from "@/lib/utils"
import { buttonVariants as kitButtonVariants } from "@/shared/ui/button-variants"

/*
 * The shadcn Button API over the kit's one button look (src/shared/ui/button-variants.ts), so every
 * button in the app has the same height, radius, border and colours whichever import it came from.
 * Every text button is 36 px (`md`); `lg` (44 px) is for the login only. Icon sizes draw the same
 * square as IconButton. New code imports Button / IconButton from @/shared/ui.
 */
type Variant = "default" | "primary" | "brand" | "lime" | "destructive" | "outline" | "secondary" | "ghost" | "link"
type Size = "default" | "sm" | "xs" | "lg" | "icon" | "icon-sm" | "icon-xs" | "icon-lg"

const KIT_VARIANT = {
  default: "primary",
  primary: "primary",
  brand: "primary",
  lime: "primary",
  destructive: "danger-fill",
  outline: "default",
  secondary: "default",
  ghost: "ghost",
  link: "ghost",
} as const satisfies Record<Variant, "default" | "primary" | "danger" | "danger-fill" | "ghost">

const ICON_SIZE: Partial<Record<Size, string>> = {
  icon: "size-control px-0",
  "icon-sm": "size-control px-0",
  "icon-xs": "size-control px-0",
  "icon-lg": "size-control-lg px-0",
}

/** A ghost icon button is the neutral IconButton look, not the accent text button. */
const ICON_GHOST = "border-transparent bg-transparent font-normal text-foreground-secondary hover:bg-sunken hover:text-foreground"
/** A link reads as text: no box, no height. */
const LINK = "h-auto border-transparent bg-transparent p-0 font-medium text-primary-ink hover:bg-transparent hover:underline underline-offset-4"

function buttonVariants({ variant = "default", size = "default", className }: { variant?: Variant | null; size?: Size | null; className?: string } = {}) {
  const v = variant ?? "default"
  const s = size ?? "default"
  const icon = ICON_SIZE[s]
  return cn(
    kitButtonVariants({ variant: KIT_VARIANT[v], size: s === "lg" ? "lg" : "md" }),
    icon,
    icon && v === "ghost" && ICON_GHOST,
    v === "link" && LINK,
    className,
  )
}

function Button({
  className,
  variant = "default",
  size = "default",
  asChild = false,
  type,
  ...props
}: React.ComponentProps<"button"> & { variant?: Variant | null; size?: Size | null; asChild?: boolean }) {
  const Comp = asChild ? Slot.Root : "button"
  return (
    <Comp
      data-slot="button"
      data-variant={variant}
      data-size={size}
      // A button inside a form submits by default; only an explicit `type="submit"` should.
      type={asChild ? undefined : (type ?? "button")}
      className={buttonVariants({ variant, size, className })}
      {...props}
    />
  )
}

export { Button, buttonVariants }
