// components/forecast/ForecastSidebarTimeline.tsx

import React, { useEffect, useState } from 'react';
import {
  VStack,
  Box,
  Text,
  Tooltip,
  Icon,
  useColorModeValue,
} from '@chakra-ui/react';
import { motion } from 'framer-motion';
import { FaBolt } from 'react-icons/fa';
import { useInView } from 'react-intersection-observer';

type Section = {
  id: number;
  title: string;
  glyph?: React.ReactNode;
};

type Props = {
  sections: Section[];
};

const MotionBox = motion(Box);

const ForecastSidebarTimeline: React.FC<Props> = ({ sections }) => {
  const [activeId, setActiveId] = useState<number>(0);
  const accent = useColorModeValue('blue.600', 'brand.electricBlue');

  // Track section in view with IntersectionObserver
  useEffect(() => {
    const observers = sections.map((section) => {
      const el = document.getElementById(`section-${section.id}`);
      if (!el) return null;

      const observer = new IntersectionObserver(
        ([entry]) => {
          if (entry.isIntersecting) setActiveId(section.id);
        },
        { threshold: 0.3 }
      );

      observer.observe(el);
      return observer;
    });

    return () => observers.forEach((observer) => observer?.disconnect());
  }, [sections]);

  const scrollToSection = (id: number) => {
    const el = document.getElementById(`section-${id}`);
    if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' });
  };

  return (
    <MotionBox
      position="fixed"
      top="140px"
      left={{ base: '5px', md: '20px' }}
      zIndex={100}
      bg="rgba(0,0,0,0.3)"
      backdropFilter="blur(10px)"
      borderRadius="xl"
      p={3}
      className="vos-glass"
    >
      <VStack spacing={4}>
        {sections.map((section) => {
          const isActive = section.id === activeId;

          return (
            <Tooltip
              key={section.id}
              label={section.title}
              hasArrow
              placement="right"
              bg="whiteAlpha.900"
              color="black"
              fontSize="xs"
            >
              <Box
                cursor="pointer"
                onClick={() => scrollToSection(section.id)}
                borderRadius="full"
                bg={isActive ? accent : 'whiteAlpha.200'}
                p={2}
                transition="all 0.2s"
              >
                {section.glyph ?? (
                  <Text fontSize="xs" color="white" fontWeight="bold">
                    {section.id}
                  </Text>
                )}
              </Box>
            </Tooltip>
          );
        })}
      </VStack>
    </MotionBox>
  );
};

export default ForecastSidebarTimeline;
