import { cn } from '../../lib/utils.js'

/** @param {{ className?: string, [key: string]: any }} props */
export function Card({ className, ...props }) {
  return (
    <div
      className={cn(
        'rounded-xl border border-zinc-800 bg-zinc-900/60 text-zinc-50 shadow-sm',
        className
      )}
      {...props}
    />
  )
}

/** @param {{ className?: string, [key: string]: any }} props */
export function CardHeader({ className, ...props }) {
  return (
    <div
      className={cn('flex flex-col space-y-1 p-5 pb-3', className)}
      {...props}
    />
  )
}

/** @param {{ className?: string, [key: string]: any }} props */
export function CardTitle({ className, ...props }) {
  return (
    <h3
      className={cn('text-sm font-semibold tracking-tight text-zinc-50', className)}
      {...props}
    />
  )
}

/** @param {{ className?: string, [key: string]: any }} props */
export function CardDescription({ className, ...props }) {
  return (
    <p className={cn('text-xs text-zinc-400', className)} {...props} />
  )
}

/** @param {{ className?: string, [key: string]: any }} props */
export function CardContent({ className, ...props }) {
  return <div className={cn('p-5 pt-2', className)} {...props} />
}
