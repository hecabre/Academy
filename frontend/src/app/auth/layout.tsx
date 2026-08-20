export default function AuthLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <div className="flex flex-1 items-center justify-center bg-zinc-50 px-4 py-12 dark:bg-zinc-950">
      <div className="flex w-full max-w-sm flex-col items-center gap-4">
        {children}
      </div>
    </div>
  );
}
