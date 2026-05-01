import React, { useState, useEffect, useMemo } from "react";
import {
  Box,
  HStack,
  VStack,
  Heading,
  Select,
  Tabs,
  TabList,
  Tab,
  Text,
  Flex,
  Image,
} from "@chakra-ui/react";
import { useTranslation } from "react-i18next";
import { motion } from "framer-motion";

/**
 * HeaderNavigation: Stabilized for SSR and HMR.
 * Implements Dynamic Language Detection and Sticky-Shrink behavior.
 */
export const HeaderNavigation = ({
  height,
  jobName,
  severity,
  setSeverity,
  posture,
  occupations,
  onJobChange,
  i18n: i18nProp,
}: any) => {
  const { t, i18n: i18nHook } = useTranslation("forecast");
  const i18n = i18nProp || i18nHook;
  const [mounted, setMounted] = useState(false);

  // SSR SAFETY GUARD: Prevents hydration mismatch and undefined errors
  useEffect(() => {
    setMounted(true);
  }, []);

  const supportedLanguages = useMemo(() => {
    const options = (i18n as any)?.options;
    if (!options || !options.supportedLngs) return ["en"];
    return options.supportedLngs.filter((l: string) => l !== "cimode");
  }, [i18n]);

  const currentLang = (i18n as any)?.language || "en";

  if (!mounted) return <Box h={height} />;

  return (
    <Box
      as={motion.header}
      position="sticky"
      top="0"
      zIndex="1000"
      bg="rgba(15, 15, 30, 0.85)"
      backdropFilter="blur(20px)"
      borderBottom="1px solid"
      borderColor="whiteAlpha.100"
      transition="height 0.3s ease-in-out"
      style={{ height }}
      px={8}
      w="full"
    >
      <Flex
        h="full"
        align="center"
        justify="space-between"
        maxW="100%"
        mx="auto"
      >
        <HStack spacing={6}>
          <VStack align="start" spacing={0}>
            <Heading size="sm" color="white">
              <Box as="span" color="brand.blue">
                deploy
              </Box>
              <Box as="span" color="brand.pink">
                Smart
              </Box>
              <Box as="span" color="whiteAlpha.700">
                .ai
              </Box>
            </Heading>
            <Select
              variant="unstyled"
              size="xs"
              value={currentLang}
              onChange={(e) => i18n?.changeLanguage(e.target.value)}
              color="brand.blue"
              cursor="pointer"
              width="fit-content"
            >
              {supportedLanguages.map((lang: string) => (
                <option
                  key={lang}
                  value={lang}
                  style={{ background: "#0F0F1E" }}
                >
                  {lang.toUpperCase()}
                </option>
              ))}
            </Select>
          </VStack>
        </HStack>

        <HStack spacing={10}>
          <VStack align="start" spacing={1}>
            <Text
              fontSize="2xs"
              color="whiteAlpha.500"
              textTransform="uppercase"
            >
              {t("header.occupation", "Professional Focus")}
            </Text>
            <Select
              value={
                occupations?.find((o: any) => o.name === jobName)?.id || ""
              }
              onChange={(e) => onJobChange(e.target.value)}
              size="sm"
              variant="filled"
              bg="whiteAlpha.100"
              width="240px"
            >
              {occupations?.map((o: any) => (
                <option
                  key={o.id}
                  value={o.id}
                  style={{ background: "#0F0F1E" }}
                >
                  {o.name}
                </option>
              ))}
            </Select>
          </VStack>

          <VStack align="start" spacing={1}>
            <Text
              fontSize="2xs"
              color="whiteAlpha.500"
              textTransform="uppercase"
            >
              {t("header.severity", "Risk Trajectory")}
            </Text>
            <Tabs
              variant="unstyled"
              index={["conservative", "baseline", "powerLaw"].indexOf(severity)}
              onChange={(i) =>
                setSeverity(["conservative", "baseline", "powerLaw"][i])
              }
            >
              <TabList bg="whiteAlpha.50" borderRadius="md" p={0.5}>
                {["conservative", "baseline", "powerLaw"].map((s) => (
                  <Tab
                    key={s}
                    fontSize="2xs"
                    px={4}
                    borderRadius="sm"
                    _selected={{ bg: "brand.blue", color: "white" }}
                  >
                    {t(`severities.${s}`, s.toUpperCase())}
                  </Tab>
                ))}
              </TabList>
            </Tabs>
          </VStack>
        </HStack>
      </Flex>
    </Box>
  );
};
