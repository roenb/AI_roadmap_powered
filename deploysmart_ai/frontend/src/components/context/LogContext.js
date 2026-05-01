// src/components/context/LogContext.js
import React, {
  createContext,
  useContext,
  useState,
  useCallback,
  useMemo,
} from "react";
import PropTypes from "prop-types";

const LogContext = createContext(undefined);

export const LogViewerProvider = ({ children }) => {
  const [isLogViewerOpen, setIsLogViewerOpen] = useState(false);
  const [currentPipelineRunId, setCurrentPipelineRunId] = useState(null);

  const openLogViewer = useCallback((runId) => {
    setCurrentPipelineRunId(runId);
    setIsLogViewerOpen(true);
  }, []);

  const closeLogViewer = useCallback(() => {
    setIsLogViewerOpen(false);
    setCurrentPipelineRunId(null);
  }, []);

  const contextValue = useMemo(
    () => ({
      isLogViewerOpen,
      currentPipelineRunId,
      openLogViewer,
      closeLogViewer,
    }),
    [isLogViewerOpen, currentPipelineRunId, openLogViewer, closeLogViewer],
  );

  return (
    <LogContext.Provider value={contextValue}>{children}</LogContext.Provider>
  );
};

LogViewerProvider.propTypes = {
  children: PropTypes.node.isRequired,
};

export const useLogViewer = () => {
  const context = useContext(LogContext);
  if (context === undefined) {
    console.warn(
      "useLogViewer called outside of LogViewerProvider. Providing fallback values.",
    );
    return {
      isLogViewerOpen: false,
      currentPipelineRunId: null,
      openLogViewer: () => {},
      closeLogViewer: () => {},
    };
  }
  return context;
};
