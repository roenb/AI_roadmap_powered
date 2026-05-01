import React from "react";
import { VStack, Heading, Text, Button, HStack, Badge } from "@chakra-ui/react";
import { MdShare } from "react-icons/md";
import { useTranslation } from "react-i18next";

export const EnterprisePivot = () => {
  const { t } = useTranslation("forecast");
  return (
    <VStack
      py={24}
      bg="whiteAlpha.50"
      borderY="1px solid"
      borderColor="whiteAlpha.100"
      spacing={10}
      px={6}
      textAlign="center"
      w="full"
      borderRadius="3xl"
    >
      <Badge colorScheme="red" p={2}>
        B2B ACTIVATION
      </Badge>
      <Heading size="2xl">{t("readyToBuild")}</Heading>
      <Text fontSize="xl" maxW="3xl" opacity={0.8}>
        {t("readyToBuildSubtitle")}
      </Text>
      <HStack spacing={6}>
        <Button
          size="lg"
          colorScheme="brand"
          h="80px"
          px={12}
          fontSize="xl"
          onClick={() => (window.location.href = "/readiness")}
        >
          {t("takeAssessment")}
        </Button>
        <Button
          size="lg"
          variant="outline"
          h="80px"
          px={12}
          fontSize="xl"
          leftIcon={<MdShare />}
        >
          Invite Your Team
        </Button>
      </HStack>
    </VStack>
  );
};
