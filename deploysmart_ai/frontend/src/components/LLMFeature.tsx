import React from "react";
import {
  Box,
  Heading,
  Text,
  Tag,
  VStack,
  useColorModeValue,
} from "@chakra-ui/react";
import { useTranslation } from "react-i18next";

/**
 * Component for an LLM-powered feature demonstration.
 * Exported as a named export to resolve DashboardComponent.tsx error.
 */
export const LLMFeature: React.FC = () => {
  const { t } = useTranslation('common');
  const bg = useColorModeValue("blue.50", "blue.900");

  return (
    <VStack
      p={6}
      bg={bg}
      borderRadius="lg"
      borderWidth="1px"
      borderColor="blue.200"
      align="stretch"
      spacing={4}
      data-testid="llm-feature"
    >
      <Heading size="md" color="blue.600">
        {t("assistant.featureTitle")}{" "}
        <Tag colorScheme="blue" size="sm">
          AI
        </Tag>
      </Heading>
      <Text fontSize="md" color="gray.700">
        {t("assistant.featureDescription")}
      </Text>
      <Text fontSize="sm" fontStyle="italic" color="gray.500">
        {t("assistant.featureExample")}
      </Text>
      <Box>
        {/* Placeholder for actual LLM interaction */}
        <Text fontWeight="bold">{t("assistant.llmResponseTitle")}:</Text>
        <Text>{t("assistant.llmResponsePlaceholder")}</Text>
      </Box>
    </VStack>
  );
};

// Default export for flexibility
export default LLMFeature;
