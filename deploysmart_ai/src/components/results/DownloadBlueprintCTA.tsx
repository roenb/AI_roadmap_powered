import React from "react";
import { Button, VStack, Text, useToast } from "@chakra-ui/react";
import { DownloadIcon } from "@chakra-ui/icons";
import { useJourneyState } from "../../state/useJourneyState";

/**
 * DownloadBlueprintCTA is gated by engagement posture.
 * Only becomes visible once the user reaches the emotional peak of the journey.
 */
export const DownloadBlueprintCTA: React.FC = () => {
  const { permissions } = useJourneyState();
  const toast = useToast();

  if (!permissions.canDownload) return null;

  const handleDownload = () => {
    toast({
      title: "Blueprint Generated",
      description:
        "Your personalized AI Readiness Strategy is being prepared for download.",
      status: "success",
      duration: 5000,
      isClosable: true,
    });
  };

  return (
    <VStack spacing="4" py="8">
      <Text fontSize="sm" color="gray.400">
        Turn this perspective into a portable strategy.
      </Text>
      <Button
        size="lg"
        colorScheme="blue"
        leftIcon={<DownloadIcon />}
        onClick={handleDownload}
        _hover={{ transform: "translateY(-2px)", boxShadow: "lg" }}
      >
        Download Your Future Blueprint
      </Button>
    </VStack>
  );
};
