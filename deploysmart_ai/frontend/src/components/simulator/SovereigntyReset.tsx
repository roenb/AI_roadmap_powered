import { Box, Button, Text, VStack, useToast, Icon, HStack } from '@chakra-ui/react';
import { keyframes } from '@emotion/react';
import { FaPowerOff, FaShieldAlt } from 'react-icons/fa';
import { useTranslation } from 'next-i18next';

// Mechanical "System Failure" animation for the button
const panicGlow = keyframes`
  0% { box-shadow: 0 0 0px rgba(229, 62, 62, 0); transform: scale(1); }
  50% { box-shadow: 0 0 25px rgba(229, 62, 62, 0.7); border-color: #FF0000; transform: scale(1.02); }
  100% { box-shadow: 0 0 0px rgba(229, 62, 62, 0); transform: scale(1); }
`;

export const SovereigntyReset = ({ stabilityScore = 0, onReset }: any) => {
  const { t } = useTranslation(['simulator', 'common']);
  const toast = useToast();
  
  // Threshold for "Critical" state increased to 30% for better UI tension
  const isCritical = stabilityScore < 30;

  const handleReset = () => {
    // 1. Trigger the logic (which now includes engine re-ignition)
    onReset();

    // 2. Clear telemetry with a high-impact notification using localized keys
    toast({
      title: t('monitoring.reset_success_title', "SOVEREIGNTY RESTORED"),
      description: t('monitoring.reset_success_desc', "Y-Axis baseline re-established. System is now GOVERNED."),
      status: "info",
      duration: 4000,
      isClosable: true,
      position: "top",
      variant: "solid"
    });
  };

  return (
    <VStack spacing={5} w="full" align="stretch">
      {/* STABILITY TELEMETRY UNIT */}
      <VStack align="start" spacing={1} w="full">
        <HStack w="full" justify="space-between">
          <Text 
            fontSize="9px" 
            color={isCritical ? "red.400" : "cyan.400"} 
            fontWeight="bold" 
            letterSpacing="0.3em"
            textTransform="uppercase"
          >
            {/* LOCALIZED: Stability Equilibrium */}
            {t('monitoring.stability_equilibrium', 'Stability Equilibrium')}
          </Text>
          <Icon 
            as={FaShieldAlt} 
            color={isCritical ? "red.400" : "cyan.400"} 
            boxSize={3} 
          />
        </HStack>
        <Text 
          fontSize="3xl" 
          color="white" 
          fontWeight="bold" 
          fontFamily="mono"
          lineHeight="1"
        >
          {stabilityScore}%
        </Text>
      </VStack>

      {/* MECHANICAL RESET BUTTON: THE INVARIANT HULL TRIGGER */}
      <Button 
        variant={isCritical ? "solid" : "outline"} 
        colorScheme={isCritical ? "red" : "cyan"}
        size="lg" 
        w="full" 
        h="52px"
        onClick={handleReset}
        leftIcon={<Icon as={FaPowerOff} />}
        fontSize="11px"
        fontWeight="bold"
        letterSpacing="0.2em"
        /* Logic: Animate only when uncontainment is high */
        animation={isCritical ? `${panicGlow} 0.8s infinite` : "none"}
        _hover={{ 
          bg: isCritical ? "red.600" : "rgba(0, 240, 255, 0.1)",
          transform: "translateY(-2px)",
          boxShadow: isCritical ? "0 0 20px red" : "0 0 15px cyan"
        }}
        _active={{ transform: "scale(0.98)" }}
        transition="all 0.3s cubic-bezier(0.175, 0.885, 0.32, 1.275)"
      >
        {/* LOCALIZED: Reset Action Text */}
        {t('controls.reset_to_invariant', 'RESET TO INVARIANT (Y-AXIS)')}
      </Button>

      <Text fontSize="9px" color="gray.600" textAlign="center" fontStyle="italic">
         "{t('monitoring.reset_instruction', 'Force a hardware halt to re-align the substrate.')}"
      </Text>
    </VStack>
  );
};