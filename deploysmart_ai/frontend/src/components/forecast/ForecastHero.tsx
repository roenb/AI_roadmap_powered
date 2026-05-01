import React from 'react';
import { Box, Heading, Text, VStack, Container, Flex, Icon, Divider, Badge } from '@chakra-ui/react';
import { FaHistory, FaBalanceScale } from 'react-icons/fa';
import { motion } from 'framer-motion';
import { useTranslation } from 'next-i18next';

const MotionBox = motion(Box) as any;

export const ForecastHero = () => {
  const { t } = useTranslation('forecast');

  return (
    <Container maxW="container.xl" py={24} position="relative">
      <VStack spacing={6} textAlign="center" align="center">
        
        {/* 1. THE REALITY BADGE */}
        <MotionBox 
          initial={{ opacity: 0, y: 10 }} 
          animate={{ opacity: 1, y: 0 }} 
          transition={{ duration: 0.6 }}
        >
          <Badge 
            bg="transparent" 
            color="red.400" 
            px={3} py={1} 
            fontSize="xs"
            borderRadius="sm" 
            border="1px solid" 
            borderColor="red.500"
            mb={4}
            letterSpacing="0.2em"
            className="font-mono"
          >
            {t('hero.badge', 'SYSTEM ALERT: 2024–2028')}
          </Badge>
        </MotionBox>

        {/* 2. THE PUNCHY HEADLINE (Integrated Color Wash + White Anchor) */}
        <MotionBox 
          initial={{ opacity: 0, scale: 0.95 }} 
          animate={{ opacity: 1, scale: 1 }} 
          transition={{ delay: 0.2, duration: 0.8 }}
        >
          <Heading 
            size="3xl" 
            lineHeight="1.1"
            fontWeight="bold"
            pb={4}
          >
            {/* PART 1: The Machine Color Wash */}
            <Box
              as="span"
              display="block"
              bgGradient="linear(to-r, cyan.400, blue.500, purple.600, cyan.400)"
              bgSize="200% auto"
              bgClip="text"
              sx={{
                animation: "shimmer 4s linear infinite",
              }}
            >
              {t('hero.title_main', "The Algorithm Doesn't Hate You.")}
            </Box>

            {/* PART 2: The Human White Anchor */}
            <Box as="span" color="white" display="block" mt={2}>
              {t('hero.title_accent', "It Just Doesn't See You.")}
            </Box>
          </Heading>
        </MotionBox>

        {/* 3. THE "GHOST" NARRATIVE */}
        <MotionBox 
          initial={{ opacity: 0 }} 
          animate={{ opacity: 1 }} 
          transition={{ delay: 0.5, duration: 1 }}
          maxW="2xl"
        >
          <Text fontSize="xl" color="gray.300" lineHeight="1.6" mb={4}>
            {t('hero.hook_primary', "In an optimized system, what cannot be measured becomes invisible.")}{" "}
            <Box 
              as="span" 
              color="white" 
              dangerouslySetInnerHTML={{ __html: t('hero.hook_secondary', "If your contribution isn't captured by the data, <strong>you are cut off from the resources.</strong>") }} 
            />
          </Text>
          
          <Text fontSize="lg" color="brand.electricBlue" fontStyle="italic" fontWeight="medium">
            {t('hero.final_question', "Will you steer the change, or become a ghost?")}
          </Text>
        </MotionBox>

        {/* 4. ANCHORS */}
        <Flex 
          gap={8} 
          pt={10} 
          opacity={0.6} 
          color="gray.500" 
          fontSize="xs" 
          textTransform="uppercase" 
          letterSpacing="widest"
        >
          <Flex align="center" gap={2}>
            <Icon as={FaHistory} /> {t('hero.anchor_history', 'Patterns of History')}
          </Flex>
          <Divider orientation="vertical" h="16px" borderColor="gray.700" />
          <Flex align="center" gap={2}>
            <Icon as={FaBalanceScale} /> {t('hero.anchor_physics', 'Laws of Efficiency')}
          </Flex>
        </Flex>

      </VStack>
    </Container>
  );
};