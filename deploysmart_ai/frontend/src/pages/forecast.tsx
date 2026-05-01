import React from 'react';
import { Box, Container, Heading, Text, SimpleGrid, Icon, Badge } from '@chakra-ui/react';
import { motion } from 'framer-motion';
import { FaChartLine, FaWind, FaExclamationTriangle } from 'react-icons/fa';
import PublicHeader from '../components/Layout/PublicHeader';
import Footer from '../components/Layout/Footer';
import { useTranslation } from 'next-i18next';
import { serverSideTranslations } from 'next-i18next/serverSideTranslations';

// [FIX] Standard Framer Motion syntax
const MotionBox = motion(Box);

export default function ForecastPage() {
  const { t } = useTranslation('forecast');

  return (
    <Box bg="black" minH="100vh" color="white" display="flex" flexDirection="column">
      <PublicHeader />
      <Container maxW="container.xl" flex="1" py={16}>
        <MotionBox
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.8 }}
        >
          <Badge mb={4} colorScheme="purple" variant="outline" px={3} py={1} letterSpacing="widest">
            {t('telemetry.status_active', 'CONTAINMENT ACTIVE')}
          </Badge>
          
          <Heading mb={6} bgGradient="linear(to-r, cyan.400, purple.500)" bgClip="text" size="3xl">
            {t('telemetry.title', 'System Forecast')}
          </Heading>
          
          <Text color="gray.400" mb={12} fontSize="xl" maxW="3xl" lineHeight="tall">
            {t('telemetry.teaser.description', 'Static models fail in dynamic systems. Review the projected impact of AGI pressure on your organizational hull.')}
          </Text>

          <SimpleGrid columns={[1, 2, 3]} spacing={8}>
            <Box p={8} border="1px solid" borderColor="whiteAlpha.200" borderRadius="xl" bg="whiteAlpha.50" _hover={{ borderColor: 'cyan.500' }} transition="all 0.3s">
                <Icon as={FaChartLine} w={8} h={8} color="cyan.400" mb={4} />
                <Heading size="md" mb={3}>Linear Trajectory</Heading>
                <Text color="gray.400" fontSize="sm">Standard operational output currently tracking at nominal efficiency.</Text>
            </Box>
            <Box p={8} border="1px solid" borderColor="whiteAlpha.200" borderRadius="xl" bg="whiteAlpha.50" _hover={{ borderColor: 'purple.500' }} transition="all 0.3s">
                <Icon as={FaWind} w={8} h={8} color="purple.400" mb={4} />
                <Heading size="md" mb={3}>Market Shear</Heading>
                <Text color="gray.400" fontSize="sm">External agentic pressure is creating high-frequency volatility.</Text>
            </Box>
            <Box p={8} border="1px solid" borderColor="red.900" borderRadius="xl" bg="rgba(255, 0, 0, 0.05)" _hover={{ bg: 'rgba(255, 0, 0, 0.1)' }} transition="all 0.3s">
                <Icon as={FaExclamationTriangle} w={8} h={8} color="red.500" mb={4} />
                <Heading size="md" mb={3} color="red.200">Structural Integrity</Heading>
                <Text color="red.100" fontSize="sm">Critical Warning: Manual workflows detected in high-velocity loops.</Text>
            </Box>
          </SimpleGrid>
        </MotionBox>
      </Container>
      <Footer />
    </Box>
  );
}

export const getStaticProps = async ({ locale }: { locale: string }) => ({
  props: {
    ...(await serverSideTranslations(locale || 'en', ['common', 'forecast'])),
  },
});