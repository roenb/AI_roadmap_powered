import React from 'react';
import { SimpleGrid, Box, VStack, Text, Icon, Tooltip, useColorModeValue } from '@chakra-ui/react';
import { FaRocket, FaStore, FaBuilding, FaBolt, FaLandmark, FaGlobeEurope } from 'react-icons/fa';
import { useTranslation } from 'next-i18next';
import { ORG_PROFILES } from '../../data/orgProfiles';

// Map string IDs to Icons
const ICON_MAP: any = {
  rocket: FaRocket,
  store: FaStore,
  building: FaBuilding,
  bolt: FaBolt,
  landmark: FaLandmark,
  globe: FaGlobeEurope
};

interface Props {
  selectedId: string;
  onSelect: (id: string) => void;
}

export const OrganizationSelector = ({ selectedId, onSelect }: Props) => {
  const { t } = useTranslation('roadmap');

  return (
    <SimpleGrid columns={{ base: 2, md: 3, lg: 6 }} spacing={4} w="full" mb={8}>
      {Object.values(ORG_PROFILES).map((profile) => {
        const isSelected = selectedId === profile.id;
        const IconComponent = ICON_MAP[profile.icon];

        return (
          <Tooltip 
            key={profile.id} 
            label={t(profile.tooltipKey)} 
            hasArrow 
            placement="top"
            bg="gray.900" 
            color="white"
            p={3}
            borderRadius="md"
          >
            <Box
              onClick={() => onSelect(profile.id)}
              className="vos-glass" // Uses your existing glassmorphism
              cursor="pointer"
              p={4}
              borderRadius="xl"
              border="1px solid"
              borderColor={isSelected ? "cyan.400" : "whiteAlpha.100"}
              bg={isSelected ? "whiteAlpha.100" : "transparent"}
              position="relative"
              transition="all 0.3s"
              _hover={{
                transform: "translateY(-2px)",
                borderColor: "cyan.500",
                boxShadow: "0 0 15px rgba(0, 243, 255, 0.2)"
              }}
              // Pulse effect for Critical Infra or NATO
              animation={profile.id === 'kritis' || profile.id === 'nato' 
                ? "borderPulse 4s infinite" 
                : "none"
              }
            >
              <VStack spacing={3}>
                <Icon 
                    as={IconComponent} 
                    boxSize={6} 
                    color={isSelected ? "cyan.400" : (profile.id === 'kritis' ? "red.400" : "gray.400")} 
                />
                <Text 
                    fontSize="xs" 
                    fontWeight="bold" 
                    textAlign="center" 
                    color={isSelected ? "white" : "gray.400"}
                >
                  {t(profile.translationKey)}
                </Text>
              </VStack>
            </Box>
          </Tooltip>
        );
      })}
    </SimpleGrid>
  );
};