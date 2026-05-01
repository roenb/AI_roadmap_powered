import React, { useState, useEffect } from "react";
import { Progress, Box, Text, VStack } from "@chakra-ui/react";
// @ts-ignore - Ignore missing types if the user hasn't run npm install yet, but this is the correct module
import useWebSocket, { ReadyState } from "react-use-websocket";

interface Props {
  onComplete: () => void;
}

export const EnrichmentProgress = ({ onComplete }: Props) => {
  const socketUrl = process.env.NEXT_PUBLIC_WS_URL || "ws://localhost:8000/ws/enrichment";
  
  const { sendMessage, lastMessage, readyState } = useWebSocket(socketUrl, {
    shouldReconnect: (closeEvent) => true,
  });

  const [progress, setProgress] = useState(0);

  useEffect(() => {
    if (lastMessage !== null) {
      const data = JSON.parse(lastMessage.data);
      if (data.progress) {
        setProgress(data.progress);
        if (data.progress >= 100) {
          onComplete();
        }
      }
    }
  }, [lastMessage, onComplete]);

  const connectionStatus = {
    [ReadyState.CONNECTING]: 'Connecting',
    [ReadyState.OPEN]: 'Open',
    [ReadyState.CLOSING]: 'Closing',
    [ReadyState.CLOSED]: 'Closed',
    [ReadyState.UNINSTANTIATED]: 'Uninstantiated',
  }[readyState];

  return (
    <VStack spacing={4} w="full" p={10} bg="gray.900" borderRadius="xl">
      <Text color="cyan.400" fontWeight="bold">Neural Data Enrichment In Progress</Text>
      <Progress 
        value={progress} 
        size="sm" 
        colorScheme="cyan" 
        w="full" 
        borderRadius="full" 
        hasStripe 
        isAnimated 
      />
      <Text fontSize="xs" color="gray.500">Status: {connectionStatus}</Text>
    </VStack>
  );
};