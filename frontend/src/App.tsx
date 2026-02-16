import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MapView } from "@/components/map/MapContainer";
import { Sidebar } from "@/components/ui/Sidebar";
import { SearchBar } from "@/components/search/SearchBar";
import { ZoneFilterPanel } from "@/components/filters/ZoneFilterPanel";
import { RoutingPanel } from "@/components/routing/RoutingPanel";
import { ErrorBoundary } from "@/components/ui/ErrorBoundary";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 2,
      staleTime: 60 * 1000,
    },
  },
});

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <ErrorBoundary>
        <div className="relative h-full w-full">
          <MapView />
          <Sidebar>
            <SearchBar />
            <ZoneFilterPanel />
            <RoutingPanel />
          </Sidebar>
        </div>
      </ErrorBoundary>
    </QueryClientProvider>
  );
}
