import React from "react";
import { Box, Heading, Text, VStack, HStack, Icon } from "@chakra-ui/react";
import { MdSecurity } from "react-icons/md";
import { useTranslation } from "react-i18next";

export const StrategyChallenge = ({ jobName }: { jobName: string }) => {
  const { t } = useTranslation("forecast");
  return (
    <Box
      p={12}
      bg="rgba(15, 15, 30, 0.95)"
      borderRadius="4xl"
      border="1px solid rgba(255, 255, 255, 0.1)"
      boxShadow="dark-lg"
      w="full"
    >
      <Heading size="md" color="#FF5A5F" mb={8} letterSpacing="widest">
        CEO STRATEGY CHALLENGE
      </Heading>
      <Text color="whiteAlpha.800" fontSize="sm" mb={8}>
        Based on the <b>{jobName}</b> trajectory, ask leadership:
      </Text>
      <VStack align="stretch" spacing={6}>
        {[t("whoWeAre.ceoQ1"), t("whoWeAre.ceoQ2"), t("whoWeAre.ceoQ3")].map(
          (q, i) => (
            <HStack
              key={i}
              p={5}
              bg="whiteAlpha.50"
              borderRadius="xl"
              borderLeft="4px solid"
              borderColor="#FF5A5F"
            >
              <Icon as={MdSecurity} color="#FF5A5F" />
              <Text fontWeight="medium">{q}</Text>
            </HStack>
          ),
        )}
      </VStack>
    </Box>
  );
};
