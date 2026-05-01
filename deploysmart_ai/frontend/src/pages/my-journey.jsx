import React, { useState, useEffect, useCallback } from "react";
import { apiClient } from "../utils/apiClient";
import {
  Box,
  Heading,
  VStack,
  Text,
  Spinner,
  Center,
  SimpleGrid,
  Card,
  CardHeader,
  CardBody,
  Stat,
  StatLabel,
  StatNumber,
  StatHelpText,
  useToast,
  Tag,
  Button,
  HStack,
} from "@chakra-ui/react";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from "recharts";
import MainLayout from "../components/Layout/MainLayout";
import { useTranslation } from "react-i18next";

const brandRed = "#FF5A5F"; // Warm human energy
const brandBlue = "#4A90E2"; // Cool AI intelligence
const duotoneGradient = `linear(to-r, ${brandRed}, ${brandBlue})`;

const RiskTrendChart = ({ data }) => (
  <ResponsiveContainer width="100%" height={300}>
    <LineChart data={data} margin={{ top: 10, right: 30, left: 0, bottom: 5 }}>
      <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
      <XAxis dataKey="month" stroke="white" />
      <YAxis
        stroke="white"
        label={{
          value: "Avg Risk (%)",
          angle: -90,
          position: "insideLeft",
          fill: "white",
        }}
        domain={[0, 100]}
      />
      <Tooltip
        contentStyle={{
          background: "rgba(0,0,0,0.8)",
          border: "none",
          color: "white",
        }}
      />
      <Legend />
      <Line
        type="monotone"
        dataKey="average_risk"
        stroke={brandBlue}
        strokeWidth={3}
        dot={{ stroke: brandBlue, strokeWidth: 2, r: 4 }}
        activeDot={{ r: 8 }}
        name="Average Risk Score"
      />
    </LineChart>
  </ResponsiveContainer>
);

const HistoryCard = ({ historyItem }) => {
  const isHighRisk = historyItem.risk_percentage > 60;
  const color = isHighRisk ? brandRed : brandBlue;
  const { t } = useTranslation('common');

  return (
    <Card
      bg="whiteAlpha.100"
      backdropFilter="blur(10px)"
      border={`1px solid ${color}40`}
      boxShadow="lg"
      _hover={{ boxShadow: `0 0 20px ${color}80` }}
      transition="all 0.3s"
    >
      <CardHeader pb={0}>
        <HStack justifyContent="space-between">
          <Heading size="md" color={color}>
            {historyItem.job_title}
          </Heading>
          <Tag size="sm" variant="solid" bg={color}>
            {historyItem.severity}
          </Tag>
        </HStack>
      </CardHeader>
      <CardBody>
        <VStack align="start" spacing={2}>
          <Text fontSize="xl" fontWeight="bold" color="white">
            {t("dashboard:risk")}: {historyItem.risk_percentage}%
          </Text>
          <Text fontSize="sm" color="whiteAlpha.700">
            {t("dashboard:forecastedOn")}:{" "}
            {new Date(historyItem.generated_at).toLocaleDateString()}
          </Text>
          <Text fontSize="sm" color="whiteAlpha.500">
            {historyItem.is_personalized
              ? t("dashboard:personalizedModel")
              : t("dashboard:defaultResearchModel")}
          </Text>
        </VStack>
      </CardBody>
    </Card>
  );
};

export default function MyJourneyPage() {
  const [historyData, setHistoryData] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const toast = useToast();
  const { t } = useTranslation('common');

  const fetchHistory = useCallback(async () => {
    setIsLoading(true);
    try {
      // FIX: API Call now uses the corrected apiClient instance pointing to /user/history
      const response = await apiClient.get("/user/history");
      setHistoryData(response);
    } catch (error) {
      toast({
        title: t("dashboard:errorLoadingHistory"),
        description: error.message || t("dashboard:errorServerError"),
        status: "error",
        duration: 5000,
        isClosable: true,
      });
      setHistoryData(null);
    } finally {
      setIsLoading(false);
    }
  }, [toast, t]);

  useEffect(() => {
    fetchHistory();
  }, [fetchHistory]);

  const riskChange =
    historyData && historyData.risk_trend.length > 1
      ? historyData.risk_trend[historyData.risk_trend.length - 1].average_risk -
        historyData.risk_trend[0].average_risk
      : 0;

  return (
    <MainLayout>
      <Box p={8} maxW="7xl" mx="auto" color="white">
        <VStack spacing={8} align="stretch">
          <Heading size="2xl" bgGradient={duotoneGradient} bgClip="text">
            {t("dashboard:journey.title")}
          </Heading>
          <Text fontSize="xl" color="whiteAlpha.800">
            {t("dashboard:journey.subtitle")}
          </Text>

          {isLoading ? (
            <Center minH="400px">
              <Spinner size="xl" color={brandBlue} />
            </Center>
          ) : historyData && historyData.history.length > 0 ? (
            <>
              <SimpleGrid columns={{ base: 1, md: 3 }} spacing={6} py={4}>
                <Stat
                  bg="whiteAlpha.100"
                  p={5}
                  borderRadius="lg"
                  boxShadow="md"
                >
                  <StatLabel>{t("dashboard:journey.currentAvgRisk")}</StatLabel>
                  <StatNumber fontSize="3xl" color={brandBlue}>
                    {historyData.most_recent_risk}%
                  </StatNumber>
                  <StatHelpText
                    color={riskChange < 0 ? "green.400" : "red.400"}
                  >
                    {riskChange < 0
                      ? t("dashboard:decreased")
                      : t("dashboard:increased")}{" "}
                    by {Math.abs(riskChange)}% {t("dashboard:overTime")}
                  </StatHelpText>
                </Stat>
                <Stat
                  bg="whiteAlpha.100"
                  p={5}
                  borderRadius="lg"
                  boxShadow="md"
                >
                  <StatLabel>
                    {t("dashboard:journey.forecastsGenerated")}
                  </StatLabel>
                  <StatNumber fontSize="3xl" color={brandBlue}>
                    {historyData.history.length}
                  </StatNumber>
                  <StatHelpText>
                    {t("dashboard:totalHistoryItems")}
                  </StatHelpText>
                </Stat>
                <Stat
                  bg="whiteAlpha.100"
                  p={5}
                  borderRadius="lg"
                  boxShadow="md"
                >
                  <StatLabel>
                    {t("dashboard:journey.personalizedForecasts")}
                  </StatLabel>
                  <StatNumber fontSize="3xl" color={brandBlue}>
                    {
                      historyData.history.filter((h) => h.is_personalized)
                        .length
                    }
                  </StatNumber>
                  <StatHelpText>
                    {t("dashboard:generatedUsingSurvey")}
                  </StatHelpText>
                </Stat>
              </SimpleGrid>

              <Box pt={8}>
                <Heading size="lg" mb={4} color="whiteAlpha.900">
                  {t("dashboard:journey.riskTrend")}
                </Heading>
                <Box bg="whiteAlpha.100" p={6} borderRadius="lg" boxShadow="xl">
                  <RiskTrendChart data={historyData.risk_trend} />
                </Box>
              </Box>

              <Box pt={8}>
                <Heading size="lg" mb={4} color="whiteAlpha.900">
                  {t("dashboard:journey.pastSnapshots")}
                </Heading>
                <SimpleGrid columns={{ base: 1, md: 2, lg: 3 }} spacing={6}>
                  {historyData.history.map((item) => (
                    <HistoryCard key={item.id} historyItem={item} />
                  ))}
                </SimpleGrid>
              </Box>

              <Center pt={10}>
                <Button
                  colorScheme="blue"
                  onClick={() => alert("Redirect to Subscription Checkout")}
                >
                  {t("dashboard:journey.upgradeButton")}
                </Button>
              </Center>
            </>
          ) : (
            <Center minH="400px">
              <VStack>
                <Heading size="lg" color="whiteAlpha.700">
                  {t("dashboard:journey.noJourneyTitle")}
                </Heading>
                <Text color="whiteAlpha.500">
                  {t("dashboard:journey.noJourneyText")}
                </Text>
                <Button
                  colorScheme="blue"
                  mt={4}
                  onClick={() => (window.location.href = "/readiness")}
                >
                  {t("forecast:takeAssessment")}
                </Button>
              </VStack>
            </Center>
          )}
        </VStack>
      </Box>
    </MainLayout>
  );
}
