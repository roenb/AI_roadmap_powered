import React from 'react';
import { motion } from 'framer-motion';
import { FaGithub, FaStar, FaInfoCircle } from 'react-icons/fa';
import { 
  Button, Tooltip, VStack, Text, Box, Link, 
  HStack, Icon, Image, Divider 
} from '@chakra-ui/react';
import { useTranslation } from 'next-i18next';

export const GitHubActionBridge = ({ chaosLevel = 0, variant = "standard" }) => {
  const { t } = useTranslation('common');
  const calmBlue = "#00F0FF";
  const repoUrl = "https://github.com/SmartTasksOrg/deploysmart_ai";
  const isCritical = chaosLevel > 80;

  const StarInstructionManual = (
    <VStack align="start" spacing={4} p={2} maxW="340px">
      {/* SECTION 1: THE STRATEGIC QUESTION */}
      <VStack align="start" spacing={2}>
        <HStack spacing={2} color="brand.electricBlue">
          <Icon as={FaInfoCircle} />
          <Text fontWeight="bold" fontSize="xs" letterSpacing="wider">
            {t('github_bridge.label')}
          </Text>
        </HStack>
        <Text fontSize="11px" lineHeight="1.4" color="whiteAlpha.900">
          {t('github_bridge.questions.big_tech')}
        </Text>
      </VStack>

      <Divider borderColor="whiteAlpha.300" />

      {/* SECTION 2: THE MECHANICAL INSTRUCTIONS */}
      <VStack align="start" spacing={3} w="full">
        <Text fontSize="11px" fontWeight="bold" color="brand.electricBlue">
          {t('github_bridge.instructions.title')}
        </Text>
        <Box pl={2}>
          <Text fontSize="10px" color="whiteAlpha.800" mb={1}>{t('github_bridge.instructions.step_1')}</Text>
          <Text fontSize="10px" color="whiteAlpha.800">{t('github_bridge.instructions.step_2')}</Text>
        </Box>
        <Image 
          src="/assets/starring-a-repository.webp" 
          alt="GitHub Star Instruction" 
          borderRadius="md" 
          border="1px solid"
          borderColor="whiteAlpha.400"
          mt={1}
        />
      </VStack>

      <Divider borderColor="whiteAlpha.300" />

      {/* SECTION 3: THE LEGITIMACY CALL */}
      <Text fontSize="10px" fontStyle="italic" color="whiteAlpha.600">
        {t('github_bridge.tooltip_main')}
      </Text>
    </VStack>
  );

  return (
    <VStack spacing={3} align="stretch" w="full">
      <Tooltip 
        label={StarInstructionManual}
        hasArrow 
        bg="rgba(5, 10, 20, 0.98)" 
        color="white" 
        placement="top"
        border="1px solid"
        borderColor="brand.electricBlue"
        p={4}
        boxShadow="0 0 30px rgba(0, 240, 255, 0.2)"
      >
        <Box>
          <Button
            as={Link}
            href={repoUrl}
            isExternal
            variant="outline"
            borderColor={calmBlue}
            color={calmBlue}
            leftIcon={<FaGithub />}
            rightIcon={<FaStar color="gold" />}
            _hover={{ 
              bg: "rgba(0, 240, 255, 0.15)", 
              textDecoration: 'none',
              boxShadow: `0 0 20px ${calmBlue}`
            }}
            w="full"
            fontSize="xs"
            letterSpacing="0.2em"
            h="52px"
            fontWeight="bold"
            textTransform="uppercase"
          >
            {isCritical ? t('github_bridge.cta_excited') : t('github_bridge.cta_invariant')}
          </Button>
        </Box>
      </Tooltip>
      
      {variant === "verbose" && (
        <VStack spacing={3} mt={1}>
          <Text fontSize="9px" color="gray.500" fontWeight="bold" letterSpacing="0.3em">
             {t('github_bridge.phase_label')}
          </Text>
          <Text fontSize="10px" color="whiteAlpha.700" textAlign="center" lineHeight="1.6" px={2}>
            {t('github_bridge.narrative')}
          </Text>
          <Text fontSize="10px" color={calmBlue} fontStyle="italic" textAlign="center">
            "{t('github_bridge.questions.physical')}"
          </Text>
        </VStack>
      )}
    </VStack>
  );
};