import * as TabsPrimitive from '@radix-ui/react-tabs'
import { cn } from '../../lib/utils.js'

export const Tabs = TabsPrimitive.Root

/** @param {{ className?: string, [key: string]: any }} props */
export function TabsList({ className, ...props }) {
  return (
    <TabsPrimitive.List
      className={cn(
        'inline-flex h-8 items-center justify-center rounded-lg border border-zinc-800 bg-zinc-950 p-0.5 text-zinc-400',
        className
      )}
      {...props}
    />
  )
}

/** @param {{ className?: string, [key: string]: any }} props */
export function TabsTrigger({ className, ...props }) {
  return (
    <TabsPrimitive.Trigger
      className={cn(
        'inline-flex items-center justify-center whitespace-nowrap rounded-md px-3 py-1 text-xs font-medium transition-all focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-zinc-400 disabled:pointer-events-none disabled:opacity-50 data-[state=active]:bg-zinc-800 data-[state=active]:text-zinc-50 data-[state=active]:shadow-xs cursor-pointer',
        className
      )}
      {...props}
    />
  )
}

/** @param {{ className?: string, [key: string]: any }} props */
export function TabsContent({ className, ...props }) {
  return (
    <TabsPrimitive.Content
      className={cn(
        'mt-3 focus-visible:outline-none',
        className
      )}
      {...props}
    />
  )
}
