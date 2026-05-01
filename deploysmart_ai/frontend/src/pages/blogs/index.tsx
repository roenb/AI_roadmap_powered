import React from 'react';
import { Box, Container, Heading, Text, SimpleGrid, VStack, Tag, HStack, Icon, Button } from '@chakra-ui/react';
import { motion } from 'framer-motion';
import { useTranslation } from 'next-i18next';
import { serverSideTranslations } from 'next-i18next/serverSideTranslations';
import { MdArrowForward, MdTerminal, MdPsychology } from 'react-icons/md';

// FIX: Changed from named import { PublicHeader } to default import per build error logs
import PublicHeader from '../../components/Layout/PublicHeader';
import ParticlesBackground from '../../components/ParticlesBackground';
import { useJourney } from '../../components/context/JourneyContext';

const MotionBox = motion(Box);

export default function BlogIndex({ posts = [] }: any) {
  const { t } = useTranslation('common');
  // Accessing journey context to ensure AGI backprop status is visible in the UI
  const { currentStage } = useJourney();

  return (
    <Box bg="black" minH="100vh" color="white" position="relative">
      <ParticlesBackground />
      <PublicHeader />
      
      <Container maxW="container.xl" pt={32} pb={20}>
        <VStack spacing={12} align="start">
          <VStack align="start" spacing={4}>
            <HStack color="cyan.400">
              <Icon as={MdPsychology} w={6} h={6} />
              <Text fontWeight="bold" letterSpacing="widest" fontSize="sm">
                NEURAL INSIGHTS FEED
              </Text>
            </HStack>
            <Heading size="2xl" bgGradient="linear(to-r, white, whiteAlpha.600)" bgClip="text">
              Agentic Evolution Blog
            </Heading>
            <Text color="gray.400" maxW="2xl" fontSize="lg">
              Exploring the intersection of AGI magnification, backpropagation, and the future of compute-centric professional landscapes.
            </Text>
          </VStack>

          <SimpleGrid columns={{ base: 1, md: 2, lg: 3 }} spacing={8} w="full">
            {posts.map((post: any, index: number) => (
              <MotionBox
                key={post.slug || index}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: index * 0.1 }}
                p={6}
                bg="whiteAlpha.50"
                borderRadius="xl"
                border="1px solid"
                borderColor="whiteAlpha.100"
                _hover={{ borderColor: "cyan.500", bg: "whiteAlpha.100" }}
                cursor="pointer"
              >
                <VStack align="start" spacing={4}>
                  <Tag colorScheme="cyan" variant="outline">{post.category || "Research"}</Tag>
                  <Heading size="md">{post.title}</Heading>
                  <Text color="gray.400" noOfLines={3} fontSize="sm">
                    {post.excerpt}
                  </Text>
                  <Button 
                    variant="link" 
                    color="cyan.400" 
                    rightIcon={<MdArrowForward />} 
                    size="sm"
                  >
                    Read Analysis
                  </Button>
                </VStack>
              </MotionBox>
            ))}
          </SimpleGrid>
        </VStack>
      </Container>
    </Box>
  );
}

export async function getStaticProps({ locale }: any) {
  return {
    props: {
      ...(await serverSideTranslations(locale, ['common', 'nav'])),
      posts: [
        {
          title: "Magnification Ratios in 2026: A Backprop Study",
          excerpt: "How the 2025-12-30 update enabled high-quality AGI magnification across legacy model architectures.",
          slug: "magnification-ratios-2026",
          category: "Engineering"
        },
        {
          title: "From Headcount to Compute",
          excerpt: "The structural shift in corporate finance as agentic workflows become the primary labor vector.",
          slug: "headcount-to-compute",
          category: "Finance"
        }
      ]
    },
  };
}