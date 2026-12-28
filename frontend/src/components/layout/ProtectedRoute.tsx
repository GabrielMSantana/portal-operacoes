import { ReactNode } from "react";
import { Navigate } from "react-router-dom";

import { useAuth } from "@/contexts/AuthContext";
import { hasRouteAccess } from "@/lib/permissions";

type ProtectedRouteProps = {
  children: ReactNode;
  allowedGroups?: string[];
};

export default function ProtectedRoute({ children, allowedGroups }: ProtectedRouteProps) {
  const { isAuthenticated, loading, user } = useAuth();

  if (loading) {
    return (
      <div className="page-loader" role="status">
        Carregando sessão...
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  if (!hasRouteAccess(user?.grupos ?? [], allowedGroups)) {
    return <Navigate to="/" replace />;
  }

  return <>{children}</>;
}
