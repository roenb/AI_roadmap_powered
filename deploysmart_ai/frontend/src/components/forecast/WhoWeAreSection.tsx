// src/components/forecast/WhoWeAreSection.tsx

import React from "react";
import {
  VStack,
  Heading,
  SimpleGrid,
  Image,
  Text,
  Button,
  Box,
  Link
} from "@chakra-ui/react";
import { FaLinkedinIn } from "react-icons/fa";
import { useTranslation } from "react-i18next";

export const WhoWeAreSection = () => {
  const { t } = useTranslation("forecast");

  // DATA: Mapped from your provided JSON & URLs
  const profiles = [
    {
      name: "Roen Branham",
      title: "CEO & AI Strategy Architect", 
      avatar: "/assets/avatars/roen.jpg", // Ensure this image exists
      // UPDATED: Real URL
      link: "https://www.linkedin.com/in/roen-branham-167ab29/", 
      bio: "Roen leads strategic vision, integrating over a decade of deep learning research with enterprise SaaS experience. He focuses on ethical, high-RCI AI implementation that keeps humans at the center of the value chain."
    },
    {
      name: "Le Vu Thanh",
      title: "CTO & Core Engineering Lead",
      avatar: "/assets/avatars/le.jpg", // Ensure this image exists
      // UPDATED: Real URL
      link: "https://www.linkedin.com/in/lee-thanh-76aa8ba0/",
      bio: "Le is the chief architect of the Cortex engine. His expertise in large-scale system reliability and low-latency infrastructure ensures our forecasts are as accurate as they are fast."
    },
  ];

  return (
    <VStack py={24} w="full" spacing={12}>
      <VStack spacing={2} textAlign="center">
        <Text color="cyan.500" fontWeight="bold" letterSpacing="widest" fontSize="sm">
          OUR MISSION
        </Text>
        <Heading
            size="2xl"
            bgGradient="linear(to-r, #FF5A5F, #4A90E2)"
            bgClip="text"
        >
            {t("whoWeAre.title", "Architects of the Entropy Floor")}
        </Heading>
      </VStack>

      <SimpleGrid columns={{ base: 1, md: 2 }} spacing={10} w="full" maxW="5xl" px={6}>
        {profiles.map((p, i) => (
          <VStack
            key={i}
            p={8}
            bg="rgba(15,15,30,0.6)"
            borderRadius="3xl"
            border="1px solid"
            borderColor="whiteAlpha.200"
            textAlign="center"
            spacing={4}
            transition="all 0.3s"
            _hover={{ borderColor: "#4A90E2", transform: "translateY(-5px)" }}
          >
            <Image
              borderRadius="full"
              boxSize="140px"
              src={p.avatar}
              border="2px solid #4A90E2"
              objectFit="cover"
              fallbackSrc="https://via.placeholder.com/150"
            />
            
            <VStack spacing={0}>
                <Heading size="md" color="white">{p.name}</Heading>
                <Text
                bgGradient="linear(to-r, #FF5A5F, #4A90E2)"
                bgClip="text"
                fontWeight="bold"
                fontSize="sm"
                >
                {p.title}
                </Text>
            </VStack>

            <Text color="gray.400" fontSize="sm" lineHeight="tall">
                {p.bio}
            </Text>

            <Button
              size="sm"
              variant="outline"
              colorScheme="cyan"
              leftIcon={<FaLinkedinIn />}
              onClick={() => window.open(p.link, "_blank")}
              _hover={{ bg: "cyan.900" }}
            >
              Connect via LinkedIn
            </Button>
          </VStack>
        ))}
      </SimpleGrid>
    </VStack>
  );
};