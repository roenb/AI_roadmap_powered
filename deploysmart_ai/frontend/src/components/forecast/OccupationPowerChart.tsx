import React from "react";
import { Box, Heading, Text, VStack } from "@chakra-ui/react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Cell,
} from "recharts";
import { useTranslation } from "react-i18next";

export const OccupationPowerChart = ({ jobName }: { jobName: string }) => {
  const { t } = useTranslation("forecast");
  const data = [
    { name: "Manual", risk: 15 },
    { name: "Admin", risk: 45 },
    { name: jobName, risk: 72, active: true },
    { name: "Finance", risk: 85 },
    { name: "Tech", risk: 94 },
  ];
  return (
    <VStack w="full" py={20} spacing={8} maxW="6xl" mx="auto">
      <Heading
        size="xl"
        bgGradient="linear(to-r, #FF5A5F, #4A90E2)"
        bgClip="text"
      >
        {t("powerLawTitle")}
      </Heading>
      <Text opacity={0.7} textAlign="center">
        {t("powerLawSubtitle")}
      </Text>
      <Box
        w="full"
        h="400px"
        bg="rgba(255,255,255,0.02)"
        p={8}
        borderRadius="3xl"
        border="1px solid rgba(255,255,255,0.05)"
      >
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data}>
            <CartesianGrid
              strokeDasharray="3 3"
              stroke="rgba(255,255,255,0.05)"
            />
            <XAxis dataKey="name" stroke="#718096" fontSize={12} />
            <YAxis stroke="#718096" fontSize={12} />
            <Bar dataKey="risk" radius={[8, 8, 0, 0]}>
              {data.map((e, i) => (
                <Cell key={i} fill={e.active ? "#FF5A5F" : "#4A90E2"} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </Box>
    </VStack>
  );
};
