import React from "react";
import {
  Box,
  Heading,
  Text,
  VStack,
  Button,
  useColorModeValue,
} from "@chakra-ui/react";
import { useTranslation } from "react-i18next";
import { FiLayers } from "react-icons/fi";

/**
 * Component for the Team AI Roadmap Generator landing/teaser.
 * Exported as a named export to resolve DashboardComponent.tsx error.
 */
export const TeamAiRoadmapGenerator: React.FC = () => {
  const { t } = useTranslation('common');
  const bg = useColorModeValue("purple.50", "purple.900");

  const handleClick = () => {
    // Placeholder action
    alert(t("company.generatorAlert"));
  };

  return (
    <VStack
      p={6}
      bg={bg}
      borderRadius="lg"
      borderWidth="1px"
      borderColor="purple.200"
      align="stretch"
      spacing={4}
      data-testid="team-roadmap-generator"
    >
      <Heading size="md" color="purple.600">
        {t("company.generatorTitle")}
      </Heading>
      <Text fontSize="md" color="gray.700">
        {t("company.generatorDescription")}
      </Text>
      <Button
        colorScheme="purple"
        leftIcon={<FiLayers />}
        onClick={handleClick}
      >
        {t("company.generatorButton")}
      </Button>
    </VStack>
  );
};

// Default export for flexibility
export default TeamAiRoadmapGenerator;
