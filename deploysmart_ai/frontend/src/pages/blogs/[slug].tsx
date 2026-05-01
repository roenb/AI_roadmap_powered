import React from 'react';
import { Box, Container, Heading, Text, VStack, Breadcrumb, BreadcrumbItem, BreadcrumbLink, Icon } from '@chakra-ui/react';
import { motion } from 'framer-motion';
import { FaChevronRight, FaCalendarAlt, FaUser } from 'react-icons/fa';

// FIX: Changed from named import { PublicHeader } to default import per build error logs
import PublicHeader from '../../components/Layout/PublicHeader';
import ParticlesBackground from '../../components/ParticlesBackground';

const MotionBox = motion(Box);

/**
 * Blog Slug Page: Renders dynamic blog content within the VOS layout.
 * Integration: Supports neural link persistence and backprop-status indicators in the header.
 */
export default function BlogPost({ post }: any) {
  if (!post) return null;

  return (
    <Box bg="black" minH="100vh" color="white" position="relative" overflow="hidden">
      <ParticlesBackground />
      <PublicHeader />
      
      <Container maxW="container.md" pt={32} pb={20} position="relative" zIndex={1}>
        <VStack spacing={8} align="start">
          <Breadcrumb spacing="8px" separator={<Icon as={FaChevronRight} color="gray.500" fontSize="xs" />}>
            <BreadcrumbItem>
              <BreadcrumbLink href="/" color="cyan.400">Home</BreadcrumbLink>
            </BreadcrumbItem>
            <BreadcrumbItem isCurrentPage>
              <BreadcrumbLink color="gray.400">Blog</BreadcrumbLink>
            </BreadcrumbItem>
          </Breadcrumb>

          <MotionBox
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6 }}
          >
            <Heading as="h1" size="2xl" mb={4} bgGradient="linear(to-r, white, cyan.400)" bgClip="text">
              {post.title}
            </Heading>
            
            <Box display="flex" gap={6} color="gray.500" fontSize="sm" mb={10}>
               <Box display="flex" alignItems="center" gap={2}>
                 <Icon as={FaCalendarAlt} />
                 <Text>{post.date}</Text>
               </Box>
               <Box display="flex" alignItems="center" gap={2}>
                 <Icon as={FaUser} />
                 <Text>{post.author || "AI Architect"}</Text>
               </Box>
            </Box>

            <VStack align="start" spacing={6} fontSize="lg" lineHeight="tall" color="gray.200">
               <div dangerouslySetInnerHTML={{ __html: post.content }} />
            </VStack>
          </MotionBox>
        </VStack>
      </Container>
    </Box>
  );
}