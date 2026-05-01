import React from 'react';
import { Box, Heading, Text, Badge, VStack } from '@chakra-ui/react';
import { motion } from 'framer-motion';
import { useTranslation } from 'next-i18next';

// [FIX] Use Framer Motion v10 compatible syntax
const MotionBox = motion(Box);

interface Props {
  selectedType: string;
}

export const RoadmapHeader: React.FC<Props> = ({ selectedType }) => {
  const { t } = useTranslation('roadmap');

  return (
    <MotionBox
      initial={{ opacity: 0, y: -20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.6 }}
      textAlign="center"
      mb={12}
    >
      <VStack spacing={4}>
        <Badge 
          colorScheme={selectedType === 'enterprise' ? 'purple' : 'cyan'} 
          mb={2}
          variant="outline"
          letterSpacing="widest"
          px={3}
          py={1}
        >
           {t(`org.${selectedType}`, selectedType.toUpperCase())} MODE
        </Badge>
        
        <Heading 
          size="2xl" 
          bgGradient="linear(to-r, cyan.400, purple.500)" 
          bgClip="text"
          fontWeight="extrabold"
        >
          {t('header.diagnostic_mode', 'SYSTEM DIAGNOSTIC')}
        </Heading>
        
        <Text fontSize="xl" color="gray.400" maxW="2xl" mx="auto" lineHeight="tall">
          {t('header.description', 'Align your organizational physics with the incoming AGI pressure waves.')}
        </Text>
      </VStack>
    </MotionBox>
  );
};

export default RoadmapHeader;