import React, { useState } from "";
import {
  Box,
  VStack,
  Input,
  Button,
  Text,
  FormControl,
  FormLabel,
  useToast,
} from "@chakra-ui/react";
import { useJourneyState } from "../../state/useJourneyState";

/**
 * EnterpriseLeadForm handles requests for the AI Readiness Snapshot.
 * Captures professional context while maintaining a low-friction entry point.
 */
export const EnterpriseLeadForm: React.FC = () => {
  const { posture } = useJourneyState();
  const toast = useToast();
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    // Real API call to /api/leads would occur here
    setTimeout(() => {
      setLoading(false);
      toast({
        title: "Request Received",
        description: "Our team is preparing your organizational snapshot.",
        status: "success",
        duration: 5000,
      });
    }, 1000);
  };

  return (
    <Box
      as="form"
      onSubmit={handleSubmit}
      w="full"
      p="6"
      bg="whiteAlpha.50"
      borderRadius="xl"
    >
      <VStack spacing="4">
        <Text fontSize="sm" fontWeight="bold" color="brand.blue">
          ORGANIZATIONAL READINESS REQUEST
        </Text>
        <FormControl isRequired>
          <FormLabel fontSize="xs">Professional Email</FormLabel>
          <Input
            type="email"
            placeholder="name@company.com"
            bg="brand.darkNavy"
          />
        </FormControl>
        <FormControl isRequired>
          <FormLabel fontSize="xs">Company Name</FormLabel>
          <Input placeholder="Organization LLC" bg="brand.darkNavy" />
        </FormControl>
        <Button
          type="submit"
          colorScheme="blue"
          w="full"
          isLoading={loading}
          textTransform="uppercase"
          fontSize="xs"
        >
          Request Readiness Snapshot
        </Button>
        <Text fontSize="xx-small" color="gray.500" textAlign="center">
          Postural Context: {posture} | Data handled under SmartTasks Privacy
          Policy
        </Text>
      </VStack>
    </Box>
  );
};
