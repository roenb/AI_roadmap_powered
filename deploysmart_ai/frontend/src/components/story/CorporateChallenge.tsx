import React from 'react';
import { Box, SimpleGrid, Stat, StatLabel, StatNumber, StatHelpText, StatArrow, HStack, Divider, Icon, Text } from '@chakra-ui/react';
import { FaTachometerAlt } from 'react-icons/fa';
import { useTranslation } from 'next-i18next';

export const CorporateChallenge = () => {
  const { t } = useTranslation('home');

  return (
    <Box 
      bg="blackAlpha.600" 
      p={6} 
      border="1px solid" 
      borderColor="brand.neonPink" 
      borderRadius="xl" 
      mt={6}
      position="relative"
      overflow="hidden"
    >
      {/* Background Pulse Animation */}
      <Box 
        position="absolute" 
        top={0} left={0} bottom={0} w="4px" 
        bg="brand.neonPink" 
        boxShadow="0 0 15px #FF5A5F" 
      />

      <HStack spacing={8} align="center" divider={<Divider orientation="vertical" h="40px" borderColor="whiteAlpha.300" />}>
        
        {/* Label Icon */}
        <HStack color="brand.neonPink" minW="120px">
            <Icon as={FaTachometerAlt} w={5} h={5} />
            <Text fontSize="xs" fontWeight="bold" letterSpacing="widest">SYSTEM<br/>STATUS</Text>
        </HStack>

        {/* Stat 1: Entropy */}
        <Stat>
            <StatLabel color="gray.500" fontSize="xs">SIGNAL ENTROPY</StatLabel>
            <StatNumber fontSize="2xl" color="white">
                {t('corporate.stat_1')}
                <StatArrow type="increase" ml={2} />
            </StatNumber>
            <StatHelpText mb={0} fontSize="xs" color="brand.neonPink">{t('corporate.stat_1_desc')}</StatHelpText>
        </Stat>

        {/* Stat 2: Runway */}
        <Stat>
            <StatLabel color="gray.500" fontSize="xs">RUNWAY</StatLabel>
            <StatNumber fontSize="2xl" color="white">{t('corporate.stat_2')}</StatNumber>
            <StatHelpText mb={0} fontSize="xs" color="orange.300">{t('corporate.stat_2_desc')}</StatHelpText>
        </Stat>

      </HStack>
    </Box>
  );
};