import React from 'react';
import { Button, Box, Text, VStack, Icon } from '@chakra-ui/react';
import { useRouter } from 'next/router';
import { useTranslation } from 'next-i18next';
import { FaRadiation, FaFlask } from 'react-icons/fa';
import { motion } from 'framer-motion';

// [FIX] Use Framer Motion to replace broken Chakra keyframes
const MotionButton = motion(Button);

interface SimulatorNudgeProps {
  mode?: 'hidden' | 'subtle' | 'critical';
}

export const SimulatorNudge: React.FC<SimulatorNudgeProps> = ({ mode = 'hidden' }) => {
  const router = useRouter();
  const { t } = useTranslation('roadmap');

  if (mode === 'hidden') return null;

  const config = {
    subtle: {
      header: t('nudge.header_subtle', 'OPTIMIZATION AVAILABLE'),
      color: "cyan",
      icon: FaFlask,
      pulseColor: "rgba(0, 255, 255, 0.4)"
    },
    critical: {
      header: t('nudge.header_critical', 'SYSTEM CRITICAL'),
      color: "red",
      icon: FaRadiation,
      pulseColor: "rgba(255, 0, 0, 0.5)"
    }
  };

  const current = config[mode as keyof typeof config] || config.subtle;

  return (
    <Box mt={6}>
      <VStack spacing={2} align="stretch">
        <Text 
          fontSize="xx-small" 
          color={`${current.color}.300`} 
          fontWeight="bold" 
          letterSpacing="widest" 
          textAlign="center" 
          textTransform="uppercase"
        >
            {current.header}
        </Text>

        <MotionButton
            size="sm"
            variant="outline"
            colorScheme={current.color}
            leftIcon={<Icon as={current.icon} />}
            onClick={() => router.push('/forecast')}
            border="1px solid"
            animate={{
                boxShadow: [
                    `0 0 0px ${current.pulseColor}`,
                    `0 0 10px ${current.pulseColor}`,
                    `0 0 0px ${current.pulseColor}`
                ],
                opacity: [0.9, 1, 0.9]
            }}
            transition={{
                duration: 2,
                repeat: Infinity,
                ease: "easeInOut"
            }}
        >
            {t('nudge.cta', 'RUN SIMULATION')}
        </MotionButton>
      </VStack>
    </Box>
  );
};

export default SimulatorNudge;