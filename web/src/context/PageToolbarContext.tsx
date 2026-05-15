import { createContext, ReactNode, useContext, useEffect } from "react";

export type PageToolbarAction = {
  label: string;
  onClick: () => void;
};

type PageToolbarContextValue = {
  setPrimaryAction: (action: PageToolbarAction | null) => void;
};

export const PageToolbarContext = createContext<PageToolbarContextValue | undefined>(undefined);

export function PageToolbarProvider({
  children,
  value,
}: {
  children: ReactNode;
  value: PageToolbarContextValue;
}) {
  return <PageToolbarContext.Provider value={value}>{children}</PageToolbarContext.Provider>;
}

export function usePageToolbar(action: PageToolbarAction | null) {
  const context = useContext(PageToolbarContext);
  if (!context) {
    throw new Error("usePageToolbar must be used within PageToolbarProvider");
  }

  useEffect(() => {
    context.setPrimaryAction(action);
    return () => context.setPrimaryAction(null);
  }, [action, context]);
}
