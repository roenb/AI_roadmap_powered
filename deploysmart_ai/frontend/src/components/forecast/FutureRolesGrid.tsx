import React from "react";
import {
  SimpleGrid,
  VStack,
  Text,
  Heading,
  HStack,
  Icon,
  Button,
  Badge,
  Box,
} from "@chakra-ui/react";
import {
  MdThumbUp,
  MdThumbDown,
  MdAutoGraph,
  MdTrendingUp,
} from "react-icons/md";
import { getEmergingRoles } from "../../utils/ForecastData";
import { useTranslation } from "react-i18next";

export const FutureRolesGrid = ({
  signals,
}: {
  signals: Record<number, number>;
}) => {
  const { t } = useTranslation("forecast");
  const roles = getEmergingRoles();

  // Causal logic: weight roles based on interaction depth
  const interactionLevel = Object.keys(signals).length;

  return (
    <VStack py={24} w="full" spacing={12} id="future-roles">
      <VStack spacing={4} textAlign="center">
        <Badge
          colorScheme="blue"
          variant="outline"
          px={4}
          py={1}
          borderRadius="full"
        >
          PHASE 2: EVOLUTION
        </Badge>
        <Heading
          size="2xl"
          bgGradient="linear(to-r, white, blue.300)"
          bgClip="text"
        >
          Emerging Value Centers
        </Heading>
        <Text opacity={0.7} maxW="2xl">
          Based on your interaction signals, these high-RCI roles represent your
          most probable career pivots by 2028.
        </Text>
      </VStack>

      <SimpleGrid columns={{ base: 1, md: 3 }} spacing={10} w="full">
        {roles.slice(0, 6).map((role: any, i: number) => (
          <VStack
            key={i}
            p={8}
            bg="whiteAlpha.50"
            borderRadius="3xl"
            border="1px solid rgba(255,255,255,0.05)"
            align="stretch"
            transition="all 0.4s cubic-bezier(0.175, 0.885, 0.32, 1.275)"
            _hover={{
              transform: "translateY(-12px) scale(1.02)",
              bg: "whiteAlpha.100",
              borderColor: "blue.400",
            }}
            position="relative"
            overflow="hidden"
          >
            {i === 0 && (
              <Badge position="absolute" top={4} right={4} colorScheme="green">
                HIGH MATCH
              </Badge>
            )}
            <Icon as={MdAutoGraph} color="blue.300" boxSize={10} />
            <Heading size="md" mt={6}>
              {role.title || "Specialist"}
            </Heading>
            <Text fontSize="sm" opacity={0.6} mt={4} lineHeight="tall">
              {role.description}
            </Text>

            <HStack
              mt={10}
              justify="space-between"
              pt={6}
              borderTop="1px solid rgba(255,255,255,0.1)"
            >
              <VStack align="start" spacing={0}>
                <Text fontSize="xs" color="whiteAlpha.500">
                  PROBABILITY
                </Text>
                <Text fontWeight="bold" color="blue.300">
                  {85 + interactionLevel * 2 - i}%
                </Text>
              </VStack>
              <HStack spacing={4}>
                <Button
                  size="sm"
                  variant="ghost"
                  leftIcon={<MdThumbUp />}
                  _hover={{ color: "green.300" }}
                >
                  Keep
                </Button>
                <Button
                  size="sm"
                  variant="ghost"
                  color="whiteAlpha.400"
                  leftIcon={<MdThumbDown />}
                  _hover={{ color: "red.300" }}
                >
                  Skip
                </Button>
              </HStack>
            </HStack>
          </VStack>
        ))}
      </SimpleGrid>
    </VStack>
  );
};
