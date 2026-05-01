import React from 'react';
import { Box, Text, VStack, HStack, Icon, Kbd, Badge } from '@chakra-ui/react';
import { FaChrome, FaFirefox, FaSafari, FaLock, FaExclamationTriangle } from 'react-icons/fa';

export const PermissionRecovery = () => {
  // Simple browser detection
  const isChrome = navigator.userAgent.includes("Chrome");
  const isFirefox = navigator.userAgent.includes("Firefox");
  const isSafari = navigator.userAgent.includes("Safari") && !isChrome;

  return (
    <Box mt={4} p={4} bg="red.900" borderLeft="4px solid" borderColor="red.500" borderRadius="md">
      <HStack mb={2} color="red.200">
        <Icon as={FaExclamationTriangle} />
        <Text fontWeight="bold" fontSize="sm">NOTIFICATIONS BLOCKED</Text>
      </HStack>
      
      <Text fontSize="xs" color="whiteAlpha.800" mb={3}>
        The system cannot set the 24h reminder because you previously denied permission. To fix this:
      </Text>

      {isChrome && (
        <HStack spacing={3} align="start">
          <Icon as={FaLock} color="gray.400" mt={1} />
          <VStack align="start" spacing={0}>
            <Text fontSize="xs" color="white">1. Click the <Badge>Lock Icon</Badge> in your address bar (top left).</Text>
            <Text fontSize="xs" color="white">2. Toggle <Badge colorScheme="cyan">Notifications</Badge> to ON.</Text>
            <Text fontSize="xs" color="white">3. Refresh this page.</Text>
          </VStack>
        </HStack>
      )}

      {isFirefox && (
        <HStack spacing={3} align="start">
          <Icon as={FaFirefox} color="orange.400" mt={1} />
          <VStack align="start" spacing={0}>
            <Text fontSize="xs" color="white">1. Click the <Badge>Message Bubble</Badge> icon in the address bar.</Text>
            <Text fontSize="xs" color="white">2. Click the 'X' next to "Blocked".</Text>
            <Text fontSize="xs" color="white">3. Try clicking "Set Reminder" again.</Text>
          </VStack>
        </HStack>
      )}

      {(!isChrome && !isFirefox) && (
        <Text fontSize="xs" color="white">Please check your browser settings under <b>Privacy & Security &gt; Permissions</b> to allow notifications for <b>deploysmart.ai</b>.</Text>
      )}
    </Box>
  );
};