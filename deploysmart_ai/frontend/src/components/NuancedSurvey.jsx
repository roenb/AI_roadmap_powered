import { VStack, HStack, Button, Text, useToast } from "@chakra-ui/react";
import { apiClient } from "../utils/apiClient";

export const NuancedSurvey = ({ stepKey, jobLabel }) => {
  const toast = useToast();
  const levels = [
    "Strongly Disagree",
    "Disagree",
    "Neutral",
    "Agree",
    "Strongly Agree",
  ];

  const submitVibe = async (level) => {
    await apiClient.post("/survey/vibe-check", {
      keyName: stepKey,
      agreementLevel: level,
      jobLabel: jobLabel,
    });
    toast({ title: "Signal Recorded", status: "success" });
  };

  return (
    <VStack spacing={4} mt={6}>
      <Text fontWeight="bold">
        Vibe Check: How does this phase feel for your role?
      </Text>
      <HStack>
        {levels.map((l) => (
          <Button key={l} size="xs" onClick={() => submitVibe(l)}>
            {l}
          </Button>
        ))}
      </HStack>
    </VStack>
  );
};
