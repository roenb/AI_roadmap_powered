import React, { useState, useEffect, useCallback } from "react";
import {
  Box,
  Heading,
  VStack,
  FormControl,
  FormLabel,
  Select,
  Button,
  useColorMode,
  Icon,
  Flex,
  Text,
  useColorModeValue,
  Switch,
  useToast,
  Radio,
  RadioGroup,
  Stack,
  Accordion,
  AccordionItem,
  AccordionButton,
  AccordionPanel,
  AccordionIcon,
  Input,
  Textarea,
} from "@chakra-ui/react";
import { useTranslation } from "react-i18next";
import { useLang } from "../components/context/LangContext";
import {
  MdLanguage,
  MdOutlineBrightness4,
  MdOutlineBrightness7,
  MdSync,
} from "react-icons/md";
import { FaMicrochip } from "react-icons/fa";
import initialSystemConfig from "../../config/system_config.json";

export default function SettingsPage() {
  const { t } = useTranslation(["translation", "settings", "common", "config"]);
  const { lang, setLang, availableLangs, getLabel } = useLang();
  const { colorMode, setColorMode, toggleColorMode } = useColorMode();
  const toast = useToast();

  const [syncSystemTheme, setSyncSystemTheme] = useState(false);
  const [llmMode, setLlmMode] = useState("cloud");
  const [llmEndpoint, setLlmEndpoint] = useState("");
  const [llmAuthToken, setLlmAuthToken] = useState("");

  const cardBg = useColorModeValue("white", "gray.700");
  const accordionButtonBg = useColorModeValue("gray.50", "gray.600");
  const accordionButtonExpandedBg = useColorModeValue("brand.50", "brand.800");
  const accordionButtonExpandedColor = useColorModeValue(
    "brand.700",
    "brand.100",
  );

  const handleLanguageChange = useCallback(
    (event) => {
      setLang(event.target.value);
      toast({
        title: t("saveSuccess", { ns: "common" }),
        status: "success",
        duration: 2000,
        isClosable: true,
      });
    },
    [setLang, toast, t],
  );

  const handleThemeToggle = useCallback(() => {
    if (syncSystemTheme) {
      setSyncSystemTheme(false);
      localStorage.setItem("syncSystemTheme", "false");
      const newMode = colorMode === "light" ? "dark" : "light";
      setColorMode(newMode);
    } else {
      toggleColorMode();
    }
    toast({
      title: t("saveSuccess", { ns: "common" }),
      status: "success",
      duration: 2000,
      isClosable: true,
    });
  }, [syncSystemTheme, colorMode, toggleColorMode, setColorMode, toast, t]);

  const handleSyncSystemThemeChange = useCallback(
    (event) => {
      const isChecked = event.target.checked;
      setSyncSystemTheme(isChecked);
      localStorage.setItem("syncSystemTheme", isChecked.toString());
      if (isChecked) {
        setColorMode("system");
      } else {
        const lastManualMode =
          localStorage.getItem("chakra-ui-color-mode") === "dark"
            ? "dark"
            : "light";
        setColorMode(lastManualMode);
      }
      toast({
        title: t("saveSuccess", { ns: "common" }),
        status: "success",
        duration: 2000,
        isClosable: true,
      });
    },
    [setColorMode, toast, t],
  );

  const handleLlmModeChange = useCallback(
    (val) => {
      setLlmMode(val);
      if (typeof window !== "undefined") {
        localStorage.setItem("llm_mode", val);
        toast({
          title: t("saveSuccess", { ns: "common" }),
          status: "success",
          duration: 2000,
          isClosable: true,
        });
      }
    },
    [toast, t],
  );

  const handleLlmEndpointChange = useCallback((e) => {
    setLlmEndpoint(e.target.value);
  }, []);

  const handleLlmAuthTokenChange = useCallback((e) => {
    setLlmAuthToken(e.target.value);
  }, []);

  const handleSaveLlmSettings = useCallback(() => {
    if (typeof window !== "undefined") {
      const currentConfig = JSON.parse(
        localStorage.getItem("smart_config") || "{}",
      );
      const updatedConfig = {
        ...currentConfig,
        llm_endpoint: {
          url: llmEndpoint,
          authToken: llmAuthToken,
        },
      };
      localStorage.setItem(
        "smart_config",
        JSON.stringify(updatedConfig, null, 2),
      );
      toast({
        title: t("saveSuccess", { ns: "common" }),
        status: "success",
        duration: 2000,
        isClosable: true,
      });
    }
  }, [llmEndpoint, llmAuthToken, toast, t]);

  useEffect(() => {
    if (typeof window !== "undefined") {
      const storedSyncPreference = localStorage.getItem("syncSystemTheme");
      if (storedSyncPreference) {
        const syncEnabled = storedSyncPreference === "true";
        setSyncSystemTheme(syncEnabled);
        if (syncEnabled) {
          setColorMode("system");
        }
      }
      const storedConfig = JSON.parse(
        localStorage.getItem("smart_config") || "{}",
      );
      const storedLlmMode = localStorage.getItem("llm_mode");
      if (storedLlmMode) {
        setLlmMode(storedLlmMode);
      }
      if (storedConfig.llm_endpoint) {
        setLlmEndpoint(storedConfig.llm_endpoint.url || "");
        setLlmAuthToken(storedConfig.llm_endpoint.authToken || "");
      }
    }
  }, [setColorMode]);

  return (
    <Box maxW="container.md" mx="auto" py={8} px={4}>
      <Heading as="h1" size="xl" mb={8} textAlign="center">
        {t("title", { ns: "settings" })}
      </Heading>

      <VStack spacing={8} align="stretch">
        {/* Display Settings Section */}
        <Box p={6} bg={cardBg} borderRadius="lg" boxShadow="md">
          <Heading as="h2" size="lg" mb={4} borderBottomWidth="1px" pb={2}>
            {t("display", { ns: "settings" })}
          </Heading>
          <VStack spacing={6} align="stretch">
            <FormControl>
              <Flex align="center">
                <Icon as={MdLanguage} mr={2} boxSize={5} />
                <FormLabel htmlFor="language-select" mb={0} flexGrow={1}>
                  {t("language", { ns: "translation" })}
                </FormLabel>
              </Flex>
              <Select
                id="language-select"
                value={lang}
                onChange={handleLanguageChange}
                mt={2}
              >
                {(availableLangs || []).map((lng) => (
                  <option key={lng} value={lng}>
                    {getLabel(lng)}
                  </option>
                ))}
              </Select>
            </FormControl>

            <FormControl display="flex" alignItems="center">
              <Icon as={MdSync} mr={2} boxSize={5} />
              <FormLabel htmlFor="sync-system-theme" mb="0" flexGrow={1}>
                {t("syncSystemTheme", { ns: "settings" })}
              </FormLabel>
              <Switch
                id="sync-system-theme"
                isChecked={syncSystemTheme}
                onChange={handleSyncSystemThemeChange}
              />
            </FormControl>

            <FormControl>
              <Flex align="center">
                <Icon
                  as={
                    colorMode === "light"
                      ? MdOutlineBrightness7
                      : MdOutlineBrightness4
                  }
                  mr={2}
                  boxSize={5}
                />
                <FormLabel htmlFor="theme-toggle" mb={0} flexGrow={1}>
                  {t("theme", { ns: "translation" })}
                </FormLabel>
              </Flex>
              <Button
                onClick={handleThemeToggle}
                mt={2}
                variant="outline"
                width="full"
                isDisabled={syncSystemTheme}
              >
                {t("toggleTheme", { ns: "settings" })}{" "}
                {colorMode === "light"
                  ? t("theme.dark", { ns: "settings" })
                  : t("theme.light", { ns: "settings" })}{" "}
                {t("mode", { ns: "settings" })}
              </Button>
              {syncSystemTheme && (
                <Text fontSize="sm" color="gray.500" mt={1}>
                  {t("syncEnabledNote", { ns: "settings" })}
                </Text>
              )}
            </FormControl>
          </VStack>
        </Box>

        {/* LLM Mode Settings Section */}
        <Box p={6} bg={cardBg} borderRadius="lg" boxShadow="md">
          <Heading as="h2" size="lg" mb={4} borderBottomWidth="1px" pb={2}>
            {t("aiProcessingMode", { ns: "settings" })}
          </Heading>
          <Text mb={4}>{t("chooseAIProcessingMode", { ns: "settings" })}</Text>
          <RadioGroup onChange={handleLlmModeChange} value={llmMode}>
            <Stack direction="column" spacing={2}>
              <Radio value="cloud">{t("cloudMode", { ns: "settings" })}</Radio>
              <Radio value="local">{t("localMode", { ns: "settings" })}</Radio>
            </Stack>
          </RadioGroup>
        </Box>

        {/* New Accordion for Local LLM Configuration */}
        {llmMode === "local" && (
          <Box p={6} bg={cardBg} borderRadius="lg" boxShadow="md">
            <Heading as="h2" size="md" mb={4} borderBottomWidth="1px" pb={2}>
              {t("localLLMConfigTitle", { ns: "settings" })}
            </Heading>
            <VStack spacing={4} align="stretch">
              <FormControl id="localLlmEndpointUrl">
                <FormLabel>{t("endpointURL", { ns: "settings" })}</FormLabel>
                <Input
                  value={llmEndpoint}
                  onChange={handleLlmEndpointChange}
                  placeholder={t("endpointURLPlaceholder", { ns: "settings" })}
                />
              </FormControl>
              <FormControl id="localLlmAuthToken">
                <FormLabel>{t("authToken", { ns: "settings" })}</FormLabel>
                <Textarea
                  value={llmAuthToken}
                  onChange={handleLlmAuthTokenChange}
                  placeholder={t("authTokenPlaceholder", { ns: "settings" })}
                />
              </FormControl>
              <Button
                onClick={handleSaveLlmSettings}
                colorScheme="brand"
                mt={4}
              >
                {t("save", { ns: "common" })}
              </Button>
            </VStack>
          </Box>
        )}
      </VStack>
    </Box>
  );
}
