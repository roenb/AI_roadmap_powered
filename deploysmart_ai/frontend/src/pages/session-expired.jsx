import React from "react";
import NotFoundPage from "../components/NotFoundPage";
// Renamed import from original HulkFartAnimation to NotFoundPage
import dynamic from "next/dynamic";
import { Flex, Select } from "@chakra-ui/react";
import { useLang } from "../components/context/LangContext";
import { useTranslation } from "react-i18next";

const ParticlesBackground = dynamic(
  () => import("../components/ParticlesBackground").then((mod) => mod.default),
  {
    ssr: false, // Ensure it's client-side rendered
  },
);
const SessionExpiredPage = () => {
  const { t } = useTranslation("error");
  const { lang, setLang, availableLangs, getLabel } = useLang();
  const handleLanguageChange = (event) => {
    setLang(event.target.value);
  };

  return (
    <>
      {" "}
      {/* Use a fragment to wrap multiple top-level elements */}
      <ParticlesBackground />{" "}
      {/* Render ParticlesBackground first so it's in the background */}
      {/* Language Selector in Header for logged out pages */}
      <Flex
        as="header"
        width="100%"
        py={4}
        px={{ base: 4, md: 8 }}
        justifyContent="flex-end"
        alignItems="center"
        position="absolute"
        top={0}
        left={0}
        zIndex={10}
      >
        <Select
          width="120px"
          value={lang}
          onChange={handleLanguageChange}
          color="gray.100"
          borderColor="gray.600"
          bg="transparent"
          _hover={{ borderColor: "brand.500" }}
          _focus={{ borderColor: "brand.500", boxShadow: "none" }}
          sx={{
            "& option": {
              // Style the option elements directly
              color: "gray.800", // Make text dark so it's visible on light dropdown background
              background: "white", // Ensure background is light for contrast
            },
            _dark: {
              // Dark mode specific styles for options
              "& option": {
                color: "white", // White text in dark mode
                background: "gray.700", // Dark background for options
              },
            },
          }}
        >
          {(availableLangs || []).map((lng) => (
            <option key={lng} value={lng}>
              {getLabel(lng)}
            </option>
          ))}
        </Select>
      </Flex>
      {/* CRITICAL FIX: Replace HulkFart with the generic NotFoundPage component */}
      <NotFoundPage
        title={t("sessionExpired.title")}
        message={t("sessionExpired.message")}
        redirectPath="/login"
        buttonText={t("sessionExpired.button")}
      />
    </>
  );
};

export default SessionExpiredPage;

// This page should not use MainLayout
SessionExpiredPage.getLayout = function getLayout(page) {
  return page;
};
