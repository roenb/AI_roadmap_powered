// HoverInsight.tsx
import React from 'react';
import { Circle, Tooltip } from '@chakra-ui/react';
import { FaFingerprint } from 'react-icons/fa';

const insights = {
  1: 'How does your infrastructure limit or enable safe intelligence?',
  2: 'What unintended outcomes emerge from unchecked optimization?',
  3: 'What signals of decay are hidden in your current metrics?',
  4: 'Which decisions in this layer are irreversible without escalation?',
  5: 'What truths does your org structure prevent from surfacing?',
  6: 'How are tools reinforcing bias cycles silently?',
  7: 'What assumptions are no longer valid at this stage?',
  8: 'Are you solving for convenience or coherence?',
  9: 'Where is leadership resisting clarity?',
  10: 'What does your team avoid thinking about most?',
  11: 'How has this phase reinforced poor mental models?',
  12: 'Where does noise overtake signal in this phase?',
  13: 'What might a competitor see that you can’t?',
  14: 'What is your org’s unspoken final objective?'
};

const HoverInsight = ({ sectionId }: { sectionId: number }) => {
  return (
    <Tooltip label={insights[sectionId] || 'Explore the depth of this layer'} placement='top'>
      <Circle size='40px' bg='brand.neonPink' opacity={0.6} _hover={{ opacity: 1 }} animation='pulse 2s infinite'>
        <FaFingerprint color='white' />
      </Circle>
    </Tooltip>
  );
};

export default HoverInsight;